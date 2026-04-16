from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db, bcrypt
from app.models.user import User
from app.models.factory import Factory, factory_customer, factory_collaborator
from app.utils.response import ApiResponse
from app.schemas.factory import FactorySchema, FactoryCreateSchema, FactoryUpdateSchema
from app.schemas.user import UserSchema
from marshmallow import ValidationError

factory_ns = Namespace('factories', description='工厂管理')

# 初始化 Schema
factory_schema = FactorySchema()
factories_schema = FactorySchema(many=True)
factory_create_schema = FactoryCreateSchema()
factory_update_schema = FactoryUpdateSchema()
user_schema = UserSchema()

# 请求模型（用于 Swagger 文档）
factory_create_model = factory_ns.model('FactoryCreate', {
    'name': fields.String(required=True, description='工厂名称'),
    'code': fields.String(required=True, description='工厂编码'),
    'contact_person': fields.String(description='联系人'),
    'contact_phone': fields.String(description='联系电话'),
    'address': fields.String(description='地址'),
    'remark': fields.String(description='备注')
})

factory_update_model = factory_ns.model('FactoryUpdate', {
    'name': fields.String(description='工厂名称'),
    'contact_person': fields.String(description='联系人'),
    'contact_phone': fields.String(description='联系电话'),
    'address': fields.String(description='地址'),
    'status': fields.Integer(description='状态: 0-禁用 1-启用'),
    'remark': fields.String(description='备注')
})


@factory_ns.route('')
class FactoryList(Resource):
    @jwt_required()
    def get(self):
        """获取工厂列表（仅公司内部人员）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        # 只有公司内部人员可以查看所有工厂
        if current_user.user_type != 1:
            return ApiResponse.error('无权限查看工厂列表', 403)

        # 分页参数
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        name = request.args.get('name', '', type=str)

        query = Factory.query

        if name:
            query = query.filter(Factory.name.like(f'%{name}%'))

        pagination = query.order_by(Factory.id.desc()).paginate(
            page=page, per_page=page_size, error_out=False
        )

        return ApiResponse.success({
            'items': factories_schema.dump(pagination.items),
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        })

    @jwt_required()
    def post(self):
        """创建工厂（仅公司内部人员）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        # 只有公司内部人员可以创建工厂
        if current_user.user_type != 1:
            return ApiResponse.error('只有管理员可以创建工厂', 403)

        try:
            data = factory_create_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        # 检查工厂编码是否已存在
        existing_factory = Factory.query.filter_by(code=data['code']).first()
        if existing_factory:
            return ApiResponse.error('工厂编码已存在')

        # 创建工厂
        factory = Factory(
            name=data['name'],
            code=data['code'],
            contact_person=data.get('contact_person', ''),
            contact_phone=data.get('contact_phone', ''),
            address=data.get('address', ''),
            remark=data.get('remark', ''),
            status=1
        )
        factory.save()

        # 同时创建工厂主体用户
        factory_admin = User(
            username=data['code'],
            password=bcrypt.generate_password_hash('123456').decode('utf-8'),
            nickname=data['name'],
            user_type=2,
            factory_id=factory.id,
            status=1
        )
        factory_admin.save()

        result = factory_schema.dump(factory)
        result['admin_username'] = factory_admin.username
        result['admin_password'] = '123456'

        return ApiResponse.success(result, '创建成功', 201)


@factory_ns.route('/<int:factory_id>')
class FactoryDetail(Resource):
    @jwt_required()
    def get(self, factory_id):
        """获取工厂详情"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        # 权限验证
        if current_user.user_type == 1:
            pass  # 公司内部人员可以查看
        elif current_user.user_type == 2:
            if current_user.factory_id != factory_id:
                return ApiResponse.error('无权限查看', 403)
        else:
            return ApiResponse.error('无权限查看', 403)

        return ApiResponse.success(factory_schema.dump(factory))

    @jwt_required()
    def put(self, factory_id):
        """更新工厂"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        # 权限验证
        if current_user.user_type == 1:
            pass  # 公司内部人员可以更新
        elif current_user.user_type == 2:
            if current_user.factory_id != factory_id:
                return ApiResponse.error('无权限更新', 403)
        else:
            return ApiResponse.error('无权限更新', 403)

        try:
            data = factory_update_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        if 'name' in data:
            factory.name = data['name']
        if 'contact_person' in data:
            factory.contact_person = data['contact_person']
        if 'contact_phone' in data:
            factory.contact_phone = data['contact_phone']
        if 'address' in data:
            factory.address = data['address']
        if 'status' in data:
            factory.status = data['status']
        if 'remark' in data:
            factory.remark = data['remark']

        factory.save()

        return ApiResponse.success(factory_schema.dump(factory), '更新成功')

    @jwt_required()
    def delete(self, factory_id):
        """删除工厂（仅公司内部人员）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type != 1:
            return ApiResponse.error('只有管理员可以删除工厂', 403)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        # 检查是否有员工
        employee_count = User.query.filter_by(factory_id=factory_id, user_type=3).count()
        if employee_count > 0:
            return ApiResponse.error(f'请先删除工厂的员工（共 {employee_count} 名）')

        # 删除工厂主体用户
        User.query.filter_by(factory_id=factory_id, user_type=2).delete()

        # 删除工厂
        factory.delete()

        return ApiResponse.success(message='删除成功')


@factory_ns.route('/<int:factory_id>/employees')
class FactoryEmployees(Resource):
    @jwt_required()
    def get(self, factory_id):
        """获取工厂的员工列表"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        # 权限验证
        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            if current_user.factory_id != factory_id:
                return ApiResponse.error('无权限查看', 403)
        else:
            return ApiResponse.error('无权限查看', 403)

        employees = User.query.filter_by(factory_id=factory_id, user_type=3).all()

        return ApiResponse.success(user_schema.dump(employees, many=True))

    @jwt_required()
    def post(self, factory_id):
        """添加员工到工厂（仅工厂主体）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        # 只有工厂主体可以添加员工
        if current_user.user_type != 2:
            return ApiResponse.error('只有工厂主体可以添加员工', 403)

        if current_user.factory_id != factory_id:
            return ApiResponse.error('只能添加自己工厂的员工', 403)

        data = request.get_json()
        user_id = data.get('user_id')

        if not user_id:
            return ApiResponse.error('请指定用户ID', 400)

        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        if user.user_type != 3:
            return ApiResponse.error('只能添加员工类型的用户', 400)

        user.factory_id = factory_id
        user.save()

        return ApiResponse.success(user_schema.dump(user), '添加成功')


@factory_ns.route('/<int:factory_id>/customers')
class FactoryCustomers(Resource):
    @jwt_required()
    def get(self, factory_id):
        """获取工厂的客户列表"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        # 权限验证
        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            if current_user.factory_id != factory_id:
                return ApiResponse.error('无权限查看', 403)
        else:
            return ApiResponse.error('无权限查看', 403)

        customers = factory.customers

        return ApiResponse.success(user_schema.dump(customers, many=True))

    @jwt_required()
    def post(self, factory_id):
        """添加客户到工厂（仅工厂主体）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type != 2:
            return ApiResponse.error('只有工厂主体可以添加客户', 403)

        if current_user.factory_id != factory_id:
            return ApiResponse.error('只能添加自己工厂的客户', 403)

        data = request.get_json()
        user_id = data.get('user_id')

        if not user_id:
            return ApiResponse.error('请指定用户ID', 400)

        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        if user.user_type != 4:
            return ApiResponse.error('只能添加客户类型的用户', 400)

        # 检查是否已关联
        existing = db.session.query(factory_customer).filter_by(
            factory_id=factory_id, user_id=user_id
        ).first()
        if existing:
            return ApiResponse.error('客户已关联此工厂')

        # 添加关联
        db.session.execute(
            factory_customer.insert().values(factory_id=factory_id, user_id=user_id)
        )
        db.session.commit()

        return ApiResponse.success(user_schema.dump(user), '添加成功')

    @jwt_required()
    def delete(self, factory_id):
        """从工厂移除客户"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type != 2:
            return ApiResponse.error('只有工厂主体可以移除客户', 403)

        if current_user.factory_id != factory_id:
            return ApiResponse.error('只能移除自己工厂的客户', 403)

        user_id = request.args.get('user_id', type=int)
        if not user_id:
            return ApiResponse.error('请指定用户ID', 400)

        # 删除关联
        result = db.session.execute(
            factory_customer.delete().where(
                factory_customer.c.factory_id == factory_id,
                factory_customer.c.user_id == user_id
            )
        )
        db.session.commit()

        if result.rowcount == 0:
            return ApiResponse.error('客户不存在或未关联')

        return ApiResponse.success(message='移除成功')


@factory_ns.route('/<int:factory_id>/collaborators')
class FactoryCollaborators(Resource):
    @jwt_required()
    def get(self, factory_id):
        """获取工厂的协作用户列表"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        # 权限验证
        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            if current_user.factory_id != factory_id:
                return ApiResponse.error('无权限查看', 403)
        else:
            return ApiResponse.error('无权限查看', 403)

        collaborators = factory.collaborators

        return ApiResponse.success(user_schema.dump(collaborators, many=True))

    @jwt_required()
    def post(self, factory_id):
        """添加协作用户到工厂"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type != 2:
            return ApiResponse.error('只有工厂主体可以添加协作用户', 403)

        if current_user.factory_id != factory_id:
            return ApiResponse.error('只能添加自己工厂的协作用户', 403)

        data = request.get_json()
        user_id = data.get('user_id')

        if not user_id:
            return ApiResponse.error('请指定用户ID', 400)

        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        if user.user_type != 5:
            return ApiResponse.error('只能添加协作用户类型的用户', 400)

        # 检查是否已关联
        existing = db.session.query(factory_collaborator).filter_by(
            factory_id=factory_id, user_id=user_id
        ).first()
        if existing:
            return ApiResponse.error('协作用户已关联此工厂')

        # 添加关联
        db.session.execute(
            factory_collaborator.insert().values(factory_id=factory_id, user_id=user_id)
        )
        db.session.commit()

        return ApiResponse.success(user_schema.dump(user), '添加成功')

    @jwt_required()
    def delete(self, factory_id):
        """从工厂移除协作用户"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type != 2:
            return ApiResponse.error('只有工厂主体可以移除协作用户', 403)

        if current_user.factory_id != factory_id:
            return ApiResponse.error('只能移除自己工厂的协作用户', 403)

        user_id = request.args.get('user_id', type=int)
        if not user_id:
            return ApiResponse.error('请指定用户ID', 400)

        # 删除关联
        result = db.session.execute(
            factory_collaborator.delete().where(
                factory_collaborator.c.factory_id == factory_id,
                factory_collaborator.c.user_id == user_id
            )
        )
        db.session.commit()

        if result.rowcount == 0:
            return ApiResponse.error('协作用户不存在或未关联')

        return ApiResponse.success(message='移除成功')
