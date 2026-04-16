# 用户
from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db, bcrypt
from app.models.user import User
from app.models.factory import Factory, factory_customer, factory_collaborator
from app.utils.response import ApiResponse
from app.schemas.user import UserSchema, UserCreateSchema, UserUpdateSchema, UserResetPasswordSchema
from marshmallow import ValidationError

user_ns = Namespace('users', description='用户管理')

# 初始化 Schema
user_schema = UserSchema()
users_schema = UserSchema(many=True)
user_create_schema = UserCreateSchema()
user_update_schema = UserUpdateSchema()
user_reset_password_schema = UserResetPasswordSchema()

# 请求模型（用于 Swagger 文档）
user_create_model = user_ns.model('UserCreate', {
    'username': fields.String(required=True, description='用户名'),
    'password': fields.String(required=True, description='密码'),
    'nickname': fields.String(description='真实姓名'),
    'phone': fields.String(description='手机号码'),
    'user_type': fields.Integer(required=True, description='用户类型: 1-内部人员 2-工厂 3-员工 4-客户 5-协作用户'),
    'factory_id': fields.Integer(description='工厂ID（员工类型必填）')
})

user_update_model = user_ns.model('UserUpdate', {
    'nickname': fields.String(description='真实姓名'),
    'phone': fields.String(description='手机号码'),
    'status': fields.Integer(description='状态: 0-禁用 1-启用')
})

user_reset_password_model = user_ns.model('UserResetPassword', {
    'password': fields.String(required=True, description='新密码')
})

user_assign_roles_model = user_ns.model('UserAssignRoles', {
    'role_ids': fields.List(fields.Integer, required=True, description='角色ID列表')
})


@user_ns.route('')
class UserList(Resource):
    @jwt_required()
    def get(self):
        """获取用户列表（根据用户类型返回不同数据）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if not current_user:
            return ApiResponse.error('用户不存在')

        query = User.query

        # 根据用户类型控制数据权限
        if current_user.user_type == 1:            # 公司内部人员：查看所有用户
            pass

        elif current_user.user_type == 2:
            # 工厂主体：查看自己工厂相关的所有用户
            factory_id = current_user.factory_id

            # 获取员工和工厂主体（通过 factory_id 字段）
            user_ids = [u.id for u in User.query.filter(User.factory_id == factory_id).all()]

            # 获取客户（通过关联表）
            customer_ids = db.session.query(factory_customer.c.user_id).filter(
                factory_customer.c.factory_id == factory_id
            ).all()
            user_ids.extend([c[0] for c in customer_ids])

            # 获取协作用户（通过关联表）
            collaborator_ids = db.session.query(factory_collaborator.c.user_id).filter(
                factory_collaborator.c.factory_id == factory_id
            ).all()
            user_ids.extend([c[0] for c in collaborator_ids])

            # 去重
            user_ids = list(set(user_ids))
            query = query.filter(User.id.in_(user_ids))

        elif current_user.user_type == 3:
            # 工厂员工：只能看到自己的数据
            query = query.filter(User.id == current_user.id)

        elif current_user.user_type == 4:
            # 工厂客户：只能看到自己的数据
            query = query.filter(User.id == current_user.id)

        elif current_user.user_type == 5:
            # 协作用户：只能看到自己的数据
            query = query.filter(User.id == current_user.id)

        else:
            query = query.filter(User.id == current_user.id)

        users = query.all()
        return ApiResponse.success(users_schema.dump(users))

    @jwt_required()
    def post(self):
        """创建用户"""
        try:
            data = user_create_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        # 检查用户名是否已存在
        existing_user = User.query.filter_by(username=data['username']).first()
        if existing_user:
            return ApiResponse.error('用户名已存在')

        # 如果是员工类型，检查工厂是否存在
        if data['user_type'] == 3 and data.get('factory_id'):
            factory = Factory.query.get(data['factory_id'])
            if not factory:
                return ApiResponse.error('工厂不存在')

        # 创建用户
        user = User(
            username=data['username'],
            password=bcrypt.generate_password_hash(data['password']).decode('utf-8'),
            nickname=data.get('nickname', ''),
            phone=data.get('phone', ''),
            user_type=data['user_type'],
            factory_id=data.get('factory_id'),
            status=1
        )
        user.save()

        return ApiResponse.success(user_schema.dump(user), '创建成功', 201)


@user_ns.route('/<int:user_id>')
class UserDetail(Resource):
    @jwt_required()
    def get(self, user_id):
        """获取用户详情"""
        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        return ApiResponse.success(user_schema.dump(user))

    @jwt_required()
    def put(self, user_id):
        """更新用户"""
        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        try:
            data = user_update_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        if 'nickname' in data:
            user.nickname = data['nickname']
        if 'email' in data:
            user.email = data['email']
        if 'phone' in data:
            user.phone = data['phone']
        if 'status' in data:
            user.status = data['status']

        user.save()

        return ApiResponse.success(user_schema.dump(user), '更新成功')

    @jwt_required()
    def delete(self, user_id):
        """删除用户"""
        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        # 不允许删除自己
        current_user_id = get_jwt_identity()
        if str(user.id) == current_user_id:
            return ApiResponse.error('不能删除当前登录用户')

        user.delete()
        return ApiResponse.success(message='删除成功')


@user_ns.route('/<int:user_id>/reset-password')
class UserResetPassword(Resource):
    @jwt_required()
    def post(self, user_id):
        """重置用户密码"""
        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        try:
            data = user_reset_password_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        # 重置密码
        user.password = bcrypt.generate_password_hash(data['password']).decode('utf-8')
        user.save()

        return ApiResponse.success(message='密码重置成功')


@user_ns.route('/types')
class UserTypes(Resource):
    @jwt_required()
    def get(self):
        """获取用户类型列表"""
        user_types = [
            {'value': 1, 'label': '公司内部人员'},
            {'value': 2, 'label': '工厂'},
            {'value': 3, 'label': '工厂员工'},
            {'value': 4, 'label': '工厂客户'},
            {'value': 5, 'label': '工厂协作用户'}
        ]
        return ApiResponse.success(user_types)


@user_ns.route('/<int:user_id>/roles')
class UserRoles(Resource):
    @jwt_required()
    def get(self, user_id):
        """获取用户的角色列表"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        # 权限验证
        if current_user.user_type == 1:
            pass  # 公司内部人员可以查看
        elif current_user.user_type == 2:
            # 工厂主体只能查看自己工厂的用户
            if user.factory_id != current_user.factory_id and user.id != current_user.factory_id:
                return ApiResponse.error('无权限查看', 403)
        elif current_user.user_type == 3:
            # 员工只能查看自己
            if user.id != current_user.id:
                return ApiResponse.error('无权限查看', 403)
        else:
            return ApiResponse.error('无权限查看', 403)

        # 查询用户的角色
        from app.models.role import factory_user_role, Role
        from app.schemas.role import RoleSchema

        role_ids = db.session.query(factory_user_role.c.role_id).filter_by(user_id=user_id).all()
        role_ids = [r[0] for r in role_ids]

        roles = Role.query.filter(Role.id.in_(role_ids)).all() if role_ids else []
        role_schema = RoleSchema()

        return ApiResponse.success(role_schema.dump(roles, many=True))

    @jwt_required()
    def put(self, user_id):
        """分配角色给用户"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        # 只有工厂主体可以分配角色
        if current_user.user_type != 2:
            return ApiResponse.error('只有工厂主体可以分配角色', 403)

        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        # 验证用户是否属于该工厂
        factory_id = current_user.factory_id
        if user.user_type == 3:
            # 员工：检查 factory_id
            if user.factory_id != factory_id:
                return ApiResponse.error('只能分配自己工厂的用户', 403)
        elif user.user_type == 4:
            # 客户：检查关联表
            from app.models.factory import factory_customer
            is_customer = db.session.query(factory_customer).filter_by(
                factory_id=factory_id, user_id=user_id
            ).first()
            if not is_customer:
                return ApiResponse.error('只能分配自己工厂的客户', 403)
        elif user.user_type == 5:
            # 协作用户：检查关联表
            from app.models.factory import factory_collaborator
            is_collaborator = db.session.query(factory_collaborator).filter_by(
                factory_id=factory_id, user_id=user_id
            ).first()
            if not is_collaborator:
                return ApiResponse.error('只能分配自己工厂的协作用户', 403)
        elif user.user_type == 2:
            # 工厂主体自己
            if user.factory_id != factory_id:
                return ApiResponse.error('只能分配自己工厂的角色', 403)
        else:
            return ApiResponse.error('该用户类型不能分配角色', 400)

        # 获取角色ID列表
        data = request.get_json()
        role_ids = data.get('role_ids', [])

        if not isinstance(role_ids, list):
            return ApiResponse.error('role_ids 必须是数组', 400)

        # 验证角色是否存在且属于该工厂
        from app.models.role import Role, factory_user_role

        for role_id in role_ids:
            role = Role.query.get(role_id)
            if not role:
                return ApiResponse.error(f'角色ID {role_id} 不存在')
            if role.factory_id != factory_id:
                return ApiResponse.error(f'角色 {role.name} 不属于当前工厂', 403)

        # 删除原有角色分配
        db.session.execute(factory_user_role.delete().where(factory_user_role.c.user_id == user_id))

        # 添加新的角色分配
        for role_id in role_ids:
            db.session.execute(
                factory_user_role.insert().values(
                    factory_id=factory_id,
                    user_id=user_id,
                    role_id=role_id
                )
            )

        db.session.commit()

        return ApiResponse.success(message='角色分配成功')