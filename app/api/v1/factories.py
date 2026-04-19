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
# 导入通用响应模型
from app.api.v1.shared_models import get_shared_models

factory_ns = Namespace('factories', description='工厂管理')

# 获取通用响应模型
shared = get_shared_models(factory_ns)
base_response = shared['base_response']
error_response = shared['error_response']
unauthorized_response = shared['unauthorized_response']
forbidden_response = shared['forbidden_response']

# ========== 工厂查询参数 ==========
factory_query_parser = factory_ns.parser()
factory_query_parser.add_argument('page', type=int, default=1, location='args', help='页码')
factory_query_parser.add_argument('page_size', type=int, default=10, location='args', help='每页数量')
factory_query_parser.add_argument('name', type=str, location='args', help='工厂名称（模糊查询）')
factory_query_parser.add_argument('status', type=int, location='args', help='状态 (0:禁用,1:启用)', choices=[0, 1])

# ========== 工厂内用户查询参数 ==========
factory_user_query_parser = factory_ns.parser()
factory_user_query_parser.add_argument('page', type=int, default=1, location='args', help='页码')
factory_user_query_parser.add_argument('page_size', type=int, default=10, location='args', help='每页数量')
factory_user_query_parser.add_argument('username', type=str, location='args', help='用户名（模糊查询）')
factory_user_query_parser.add_argument('status', type=int, location='args', help='状态 (0:禁用,1:启用)', choices=[0, 1])

# ========== 请求模型 ==========
factory_create_model = factory_ns.model('FactoryCreate', {
    'name': fields.String(required=True, description='工厂名称', example='测试工厂', min_length=2, max_length=100),
    'code': fields.String(required=True, description='工厂编码', example='TEST001', min_length=2, max_length=50),
    'contact_person': fields.String(description='联系人', example='张三', max_length=50),
    'contact_phone': fields.String(description='联系电话', example='13800138000', max_length=20),
    'address': fields.String(description='地址', example='广东省深圳市南山区', max_length=255),
    'remark': fields.String(description='备注', max_length=500)
})

factory_update_model = factory_ns.model('FactoryUpdate', {
    'name': fields.String(description='工厂名称', min_length=2, max_length=100),
    'contact_person': fields.String(description='联系人', max_length=50),
    'contact_phone': fields.String(description='联系电话', max_length=20),
    'address': fields.String(description='地址', max_length=255),
    'status': fields.Integer(description='状态', choices=[0, 1]),
    'remark': fields.String(description='备注', max_length=500)
})

add_user_model = factory_ns.model('AddUser', {
    'user_id': fields.Integer(required=True, description='用户ID', example=1)
})

# ========== 响应模型 ==========
factory_item_model = factory_ns.model('FactoryItem', {
    'id': fields.Integer(description='工厂ID'),
    'name': fields.String(description='工厂名称'),
    'code': fields.String(description='工厂编码'),
    'contact_person': fields.String(description='联系人'),
    'contact_phone': fields.String(description='联系电话'),
    'address': fields.String(description='地址'),
    'status': fields.Integer(description='状态: 0-禁用 1-启用'),
    'remark': fields.String(description='备注'),
    'create_time': fields.String(description='创建时间'),
    'update_time': fields.String(description='更新时间')
})

factory_list_data = factory_ns.model('FactoryListData', {
    'items': fields.List(fields.Nested(factory_item_model)),
    'total': fields.Integer(description='总数'),
    'page': fields.Integer(description='当前页'),
    'page_size': fields.Integer(description='每页数量'),
    'pages': fields.Integer(description='总页数')
})

factory_create_response_data = factory_ns.model('FactoryCreateResponseData', {
    'id': fields.Integer(),
    'name': fields.String(),
    'code': fields.String(),
    'contact_person': fields.String(),
    'contact_phone': fields.String(),
    'address': fields.String(),
    'status': fields.Integer(),
    'remark': fields.String(),
    'create_time': fields.String(),
    'update_time': fields.String(),
    'admin_username': fields.String(description='工厂管理员用户名'),
    'admin_password': fields.String(description='工厂管理员初始密码')
})

user_item_model = factory_ns.model('FactoryUserItem', {
    'id': fields.Integer(description='用户ID'),
    'username': fields.String(description='用户名'),
    'nickname': fields.String(description='昵称'),
    'phone': fields.String(description='手机号'),
    'user_type': fields.Integer(description='用户类型'),
    'status': fields.Integer(description='状态')
})

user_list_data = factory_ns.model('UserListData', {
    'items': fields.List(fields.Nested(user_item_model)),
    'total': fields.Integer(),
    'page': fields.Integer(),
    'page_size': fields.Integer(),
    'pages': fields.Integer()
})

factory_list_response = factory_ns.clone('FactoryListResponse', base_response, {
    'data': fields.Nested(factory_list_data)
})

factory_item_response = factory_ns.clone('FactoryItemResponse', base_response, {
    'data': fields.Nested(factory_item_model)
})

factory_create_response = factory_ns.clone('FactoryCreateResponse', base_response, {
    'data': fields.Nested(factory_create_response_data)
})

user_list_response = factory_ns.clone('UserListResponse', base_response, {
    'data': fields.Nested(user_list_data)
})

user_item_response = factory_ns.clone('UserItemResponse', base_response, {
    'data': fields.Nested(user_item_model)
})

# 初始化 Schema
factory_schema = FactorySchema()
factories_schema = FactorySchema(many=True)
factory_create_schema = FactoryCreateSchema()
factory_update_schema = FactoryUpdateSchema()
user_schema = UserSchema()


@factory_ns.route('')
class FactoryList(Resource):
    @jwt_required()
    @factory_ns.expect(factory_query_parser)
    @factory_ns.response(200, '成功', factory_list_response)
    @factory_ns.response(401, '未登录', unauthorized_response)
    @factory_ns.response(403, '无权限', forbidden_response)
    def get(self):
        """获取工厂列表（仅公司内部人员）"""
        args = factory_query_parser.parse_args()

        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type != 1:
            return ApiResponse.error('无权限查看工厂列表', 403)

        page = args['page']
        page_size = args['page_size']
        name = args.get('name', '')
        status = args.get('status')

        query = Factory.query

        if name:
            query = query.filter(Factory.name.like(f'%{name}%'))
        if status is not None:
            query = query.filter_by(status=status)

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
    @factory_ns.expect(factory_create_model)
    @factory_ns.response(201, '创建成功', factory_create_response)
    @factory_ns.response(400, '参数错误', error_response)
    @factory_ns.response(403, '只有管理员可以创建', forbidden_response)
    @factory_ns.response(409, '工厂编码已存在', error_response)
    def post(self):
        """创建工厂（仅公司内部人员）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type != 1:
            return ApiResponse.error('只有管理员可以创建工厂', 403)

        try:
            data = factory_create_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        existing_factory = Factory.query.filter_by(code=data['code']).first()
        if existing_factory:
            return ApiResponse.error('工厂编码已存在')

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
    @factory_ns.response(200, '成功', factory_item_response)
    @factory_ns.response(404, '工厂不存在', error_response)
    @factory_ns.response(403, '无权限', forbidden_response)
    def get(self, factory_id):
        """获取工厂详情"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            if current_user.factory_id != factory_id:
                return ApiResponse.error('无权限查看', 403)
        else:
            return ApiResponse.error('无权限查看', 403)

        return ApiResponse.success(factory_schema.dump(factory))

    @jwt_required()
    @factory_ns.expect(factory_update_model)
    @factory_ns.response(200, '更新成功', factory_item_response)
    @factory_ns.response(404, '工厂不存在', error_response)
    @factory_ns.response(403, '无权限', forbidden_response)
    def put(self, factory_id):
        """更新工厂"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        if current_user.user_type == 1:
            pass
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
    @factory_ns.response(200, '删除成功', base_response)
    @factory_ns.response(404, '工厂不存在', error_response)
    @factory_ns.response(403, '只有管理员可以删除', forbidden_response)
    @factory_ns.response(409, '存在员工无法删除', error_response)
    def delete(self, factory_id):
        """删除工厂（仅公司内部人员）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type != 1:
            return ApiResponse.error('只有管理员可以删除工厂', 403)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        employee_count = User.query.filter_by(factory_id=factory_id, user_type=3).count()
        if employee_count > 0:
            return ApiResponse.error(f'请先删除工厂的员工（共 {employee_count} 名）')

        User.query.filter_by(factory_id=factory_id, user_type=2).delete()
        factory.delete()

        return ApiResponse.success(message='删除成功')


@factory_ns.route('/<int:factory_id>/employees')
class FactoryEmployees(Resource):
    @jwt_required()
    @factory_ns.expect(factory_user_query_parser)
    @factory_ns.response(200, '成功', user_list_response)
    @factory_ns.response(404, '工厂不存在', error_response)
    @factory_ns.response(403, '无权限', forbidden_response)
    def get(self, factory_id):
        """获取工厂的员工列表"""
        args = factory_user_query_parser.parse_args()

        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            if current_user.factory_id != factory_id:
                return ApiResponse.error('无权限查看', 403)
        else:
            return ApiResponse.error('无权限查看', 403)

        page = args['page']
        page_size = args['page_size']
        username = args.get('username', '')
        status = args.get('status')

        query = User.query.filter_by(factory_id=factory_id, user_type=3)

        if username:
            query = query.filter(User.username.like(f'%{username}%'))
        if status is not None:
            query = query.filter_by(status=status)

        pagination = query.order_by(User.id.desc()).paginate(
            page=page, per_page=page_size, error_out=False
        )

        return ApiResponse.success({
            'items': user_schema.dump(pagination.items),
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        })

    @jwt_required()
    @factory_ns.expect(add_user_model)
    @factory_ns.response(200, '添加成功', user_item_response)
    @factory_ns.response(403, '只有工厂主体可以添加', forbidden_response)
    @factory_ns.response(404, '用户不存在', error_response)
    @factory_ns.response(400, '用户类型错误', error_response)
    def post(self, factory_id):
        """添加员工到工厂（仅工厂主体）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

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
    @factory_ns.expect(factory_user_query_parser)
    @factory_ns.response(200, '成功', user_list_response)
    @factory_ns.response(404, '工厂不存在', error_response)
    @factory_ns.response(403, '无权限', forbidden_response)
    def get(self, factory_id):
        """获取工厂的客户列表"""
        args = factory_user_query_parser.parse_args()

        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            if current_user.factory_id != factory_id:
                return ApiResponse.error('无权限查看', 403)
        else:
            return ApiResponse.error('无权限查看', 403)

        page = args['page']
        page_size = args['page_size']
        username = args.get('username', '')
        status = args.get('status')

        customer_ids = db.session.query(factory_customer.c.user_id).filter_by(
            factory_id=factory_id
        ).all()
        customer_ids = [c[0] for c in customer_ids]

        if not customer_ids:
            return ApiResponse.success({
                'items': [],
                'total': 0,
                'page': page,
                'page_size': page_size,
                'pages': 0
            })

        query = User.query.filter(User.id.in_(customer_ids))

        if username:
            query = query.filter(User.username.like(f'%{username}%'))
        if status is not None:
            query = query.filter_by(status=status)

        pagination = query.order_by(User.id.desc()).paginate(
            page=page, per_page=page_size, error_out=False
        )

        return ApiResponse.success({
            'items': user_schema.dump(pagination.items),
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        })

    @jwt_required()
    @factory_ns.expect(add_user_model)
    @factory_ns.response(200, '添加成功', user_item_response)
    @factory_ns.response(403, '只有工厂主体可以添加', forbidden_response)
    @factory_ns.response(404, '用户不存在', error_response)
    @factory_ns.response(409, '客户已关联', error_response)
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

        existing = db.session.query(factory_customer).filter_by(
            factory_id=factory_id, user_id=user_id
        ).first()
        if existing:
            return ApiResponse.error('客户已关联此工厂')

        db.session.execute(
            factory_customer.insert().values(factory_id=factory_id, user_id=user_id)
        )
        db.session.commit()

        return ApiResponse.success(user_schema.dump(user), '添加成功')

    @jwt_required()
    @factory_ns.response(200, '移除成功', base_response)
    @factory_ns.response(403, '只有工厂主体可以移除', forbidden_response)
    @factory_ns.response(404, '客户不存在或未关联', error_response)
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
    @factory_ns.expect(factory_user_query_parser)
    @factory_ns.response(200, '成功', user_list_response)
    @factory_ns.response(404, '工厂不存在', error_response)
    @factory_ns.response(403, '无权限', forbidden_response)
    def get(self, factory_id):
        """获取工厂的协作用户列表"""
        args = factory_user_query_parser.parse_args()

        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        factory = Factory.query.get(factory_id)
        if not factory:
            return ApiResponse.error('工厂不存在')

        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            if current_user.factory_id != factory_id:
                return ApiResponse.error('无权限查看', 403)
        else:
            return ApiResponse.error('无权限查看', 403)

        page = args['page']
        page_size = args['page_size']
        username = args.get('username', '')
        status = args.get('status')

        collaborator_ids = db.session.query(factory_collaborator.c.user_id).filter_by(
            factory_id=factory_id
        ).all()
        collaborator_ids = [c[0] for c in collaborator_ids]

        if not collaborator_ids:
            return ApiResponse.success({
                'items': [],
                'total': 0,
                'page': page,
                'page_size': page_size,
                'pages': 0
            })

        query = User.query.filter(User.id.in_(collaborator_ids))

        if username:
            query = query.filter(User.username.like(f'%{username}%'))
        if status is not None:
            query = query.filter_by(status=status)

        pagination = query.order_by(User.id.desc()).paginate(
            page=page, per_page=page_size, error_out=False
        )

        return ApiResponse.success({
            'items': user_schema.dump(pagination.items),
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        })

    @jwt_required()
    @factory_ns.expect(add_user_model)
    @factory_ns.response(200, '添加成功', user_item_response)
    @factory_ns.response(403, '只有工厂主体可以添加', forbidden_response)
    @factory_ns.response(404, '用户不存在', error_response)
    @factory_ns.response(409, '协作用户已关联', error_response)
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

        existing = db.session.query(factory_collaborator).filter_by(
            factory_id=factory_id, user_id=user_id
        ).first()
        if existing:
            return ApiResponse.error('协作用户已关联此工厂')

        db.session.execute(
            factory_collaborator.insert().values(factory_id=factory_id, user_id=user_id)
        )
        db.session.commit()

        return ApiResponse.success(user_schema.dump(user), '添加成功')

    @jwt_required()
    @factory_ns.response(200, '移除成功', base_response)
    @factory_ns.response(403, '只有工厂主体可以移除', forbidden_response)
    @factory_ns.response(404, '协作用户不存在或未关联', error_response)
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
