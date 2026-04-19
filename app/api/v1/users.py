from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db, bcrypt
from app.models.user import User
from app.models.factory import Factory, factory_customer, factory_collaborator
from app.utils.response import ApiResponse
from app.schemas.user import UserSchema, UserCreateSchema, UserUpdateSchema, UserResetPasswordSchema
from marshmallow import ValidationError
# 导入通用响应模型
from app.api.v1.shared_models import get_shared_models

user_ns = Namespace('users', description='用户管理')

# 获取通用响应模型
shared = get_shared_models(user_ns)
base_response = shared['base_response']
error_response = shared['error_response']
unauthorized_response = shared['unauthorized_response']
forbidden_response = shared['forbidden_response']

# ========== 查询参数 ==========
user_query_parser = user_ns.parser()
user_query_parser.add_argument('page', type=int, default=1, location='args', help='页码')
user_query_parser.add_argument('page_size', type=int, default=10, location='args', help='每页数量')
user_query_parser.add_argument('username', type=str, location='args', help='用户名（模糊查询）')
user_query_parser.add_argument('user_type', type=int, location='args',
                               help='用户类型 (1:内部人员,2:工厂,3:员工,4:客户,5:协作用户)', choices=[1, 2, 3, 4, 5])
user_query_parser.add_argument('status', type=int, location='args', help='状态 (0:禁用,1:启用)', choices=[0, 1])
user_query_parser.add_argument('factory_id', type=int, location='args', help='工厂ID')

# ========== 请求模型 ==========
user_create_model = user_ns.model('UserCreate', {
    'username': fields.String(required=True, description='用户名', example='testuser', min_length=3, max_length=50),
    'password': fields.String(required=True, description='密码', example='123456', min_length=6, max_length=20),
    'nickname': fields.String(description='昵称', example='测试用户', max_length=50),
    'phone': fields.String(description='手机号', example='13800138000', max_length=20),
    'user_type': fields.Integer(required=True, description='用户类型', example=3, choices=[1, 2, 3, 4, 5]),
    'factory_id': fields.Integer(description='工厂ID（员工类型必填）', example=1)
})

user_update_model = user_ns.model('UserUpdate', {
    'nickname': fields.String(description='昵称', max_length=50),
    'phone': fields.String(description='手机号', max_length=20),
    'status': fields.Integer(description='状态', example=1, choices=[0, 1])
})

user_reset_password_model = user_ns.model('ResetPassword', {
    'password': fields.String(required=True, description='新密码', example='123456', min_length=6, max_length=20)
})

user_assign_roles_model = user_ns.model('AssignRoles', {
    'role_ids': fields.List(fields.Integer, required=True, description='角色ID列表', example=[1, 2])
})

# ========== 响应模型 ==========
user_item_model = user_ns.model('UserItem', {
    'id': fields.Integer(description='用户ID'),
    'user_type': fields.Integer(description='用户类型'),
    'username': fields.String(description='用户名'),
    'nickname': fields.String(description='昵称'),
    'phone': fields.String(description='手机号'),
    'avatar': fields.String(description='头像'),
    'status': fields.Integer(description='状态: 0-禁用 1-启用'),
    'factory_id': fields.Integer(description='工厂ID'),
    'create_time': fields.String(description='创建时间'),
    'last_login_time': fields.String(description='最后登录时间')
})

user_list_data = user_ns.model('UserListData', {
    'items': fields.List(fields.Nested(user_item_model)),
    'total': fields.Integer(description='总数'),
    'page': fields.Integer(description='当前页'),
    'page_size': fields.Integer(description='每页数量'),
    'pages': fields.Integer(description='总页数')
})

user_list_response = user_ns.clone('UserListResponse', base_response, {
    'data': fields.Nested(user_list_data)
})

user_item_response = user_ns.clone('UserItemResponse', base_response, {
    'data': fields.Nested(user_item_model)
})

user_types_response = user_ns.clone('UserTypesResponse', base_response, {
    'data': fields.List(fields.Nested(user_ns.model('UserTypeItem', {
        'value': fields.Integer(),
        'label': fields.String()
    })))
})

# 初始化 Schema
user_schema = UserSchema()
users_schema = UserSchema(many=True)
user_create_schema = UserCreateSchema()
user_update_schema = UserUpdateSchema()
user_reset_password_schema = UserResetPasswordSchema()


@user_ns.route('')
class UserList(Resource):
    @jwt_required()
    @user_ns.expect(user_query_parser)
    @user_ns.response(200, '成功', user_list_response)
    @user_ns.response(401, '未登录', unauthorized_response)
    @user_ns.response(403, '无权限', forbidden_response)
    def get(self):
        """获取用户列表"""
        args = user_query_parser.parse_args()

        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if not current_user:
            return ApiResponse.error('用户不存在')

        page = args['page']
        page_size = args['page_size']
        username = args.get('username', '')
        user_type = args.get('user_type')
        status = args.get('status')

        query = User.query

        if current_user.user_type == 1:
            factory_id = args.get('factory_id')
            if factory_id:
                query = query.filter(User.factory_id == factory_id)
        elif current_user.user_type == 2:
            factory_id = current_user.factory_id
            query = query.filter((User.factory_id == factory_id) | (User.id == factory_id))
        else:
            query = query.filter(User.id == current_user.id)

        if username:
            query = query.filter(User.username.like(f'%{username}%'))
        if user_type:
            query = query.filter_by(user_type=user_type)
        if status is not None:
            query = query.filter_by(status=status)

        pagination = query.order_by(User.id.desc()).paginate(
            page=page, per_page=page_size, error_out=False
        )

        return ApiResponse.success({
            'items': users_schema.dump(pagination.items),
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        })

    @jwt_required()
    @user_ns.expect(user_create_model)
    @user_ns.response(201, '创建成功', user_item_response)
    @user_ns.response(400, '参数错误', error_response)
    @user_ns.response(409, '用户名已存在', error_response)
    def post(self):
        """创建用户"""
        try:
            data = user_create_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        existing_user = User.query.filter_by(username=data['username']).first()
        if existing_user:
            return ApiResponse.error('用户名已存在')

        if data['user_type'] == 3 and data.get('factory_id'):
            factory = Factory.query.get(data['factory_id'])
            if not factory:
                return ApiResponse.error('工厂不存在')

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
    @user_ns.response(200, '成功', user_item_response)
    @user_ns.response(404, '用户不存在', error_response)
    def get(self, user_id):
        """获取用户详情"""
        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        return ApiResponse.success(user_schema.dump(user))

    @jwt_required()
    @user_ns.expect(user_update_model)
    @user_ns.response(200, '更新成功', user_item_response)
    @user_ns.response(404, '用户不存在', error_response)
    def put(self, user_id):
        """更新用户信息"""
        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        try:
            data = user_update_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        if 'nickname' in data:
            user.nickname = data['nickname']
        if 'phone' in data:
            user.phone = data['phone']
        if 'status' in data:
            user.status = data['status']

        user.save()

        return ApiResponse.success(user_schema.dump(user), '更新成功')

    @jwt_required()
    @user_ns.response(200, '删除成功', base_response)
    @user_ns.response(404, '用户不存在', error_response)
    @user_ns.response(403, '不能删除自己', forbidden_response)
    def delete(self, user_id):
        """删除用户"""
        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        current_user_id = get_jwt_identity()
        if str(user.id) == current_user_id:
            return ApiResponse.error('不能删除当前登录用户')

        user.delete()
        return ApiResponse.success(message='删除成功')


@user_ns.route('/<int:user_id>/reset-password')
class UserResetPassword(Resource):
    @jwt_required()
    @user_ns.expect(user_reset_password_model)
    @user_ns.response(200, '重置成功', base_response)
    @user_ns.response(404, '用户不存在', error_response)
    def post(self, user_id):
        """重置用户密码"""
        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        try:
            data = user_reset_password_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        user.password = bcrypt.generate_password_hash(data['password']).decode('utf-8')
        user.save()

        return ApiResponse.success(message='密码重置成功')


@user_ns.route('/<int:user_id>/roles')
class UserRoles(Resource):
    @jwt_required()
    @user_ns.response(200, '成功', base_response)
    @user_ns.response(404, '用户不存在', error_response)
    def get(self, user_id):
        """获取用户的角色列表"""
        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        from app.models.role import factory_user_role, Role
        from app.schemas.role import RoleSchema

        role_ids = db.session.query(factory_user_role.c.role_id).filter_by(user_id=user_id).all()
        role_ids = [r[0] for r in role_ids]

        roles = Role.query.filter(Role.id.in_(role_ids)).all() if role_ids else []
        role_schema = RoleSchema()

        return ApiResponse.success(role_schema.dump(roles, many=True))

    @jwt_required()
    @user_ns.expect(user_assign_roles_model)
    @user_ns.response(200, '分配成功', base_response)
    @user_ns.response(403, '无权限', forbidden_response)
    @user_ns.response(404, '用户不存在', error_response)
    def put(self, user_id):
        """分配角色给用户（仅工厂主体）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type != 2:
            return ApiResponse.error('只有工厂主体可以分配角色', 403)

        user = User.query.get(user_id)
        if not user:
            return ApiResponse.error('用户不存在')

        factory_id = current_user.factory_id

        if user.user_type == 3:
            if user.factory_id != factory_id:
                return ApiResponse.error('只能分配自己工厂的用户', 403)
        elif user.user_type == 2:
            if user.factory_id != factory_id:
                return ApiResponse.error('只能分配自己工厂的角色', 403)
        else:
            is_related = db.session.query(factory_customer).filter_by(
                factory_id=factory_id, user_id=user_id
            ).first()
            if not is_related:
                is_related = db.session.query(factory_collaborator).filter_by(
                    factory_id=factory_id, user_id=user_id
                ).first()
            if not is_related:
                return ApiResponse.error('只能分配自己工厂的用户', 403)

        data = request.get_json()
        role_ids = data.get('role_ids', [])

        from app.models.role import Role, factory_user_role

        for role_id in role_ids:
            role = Role.query.get(role_id)
            if not role or role.factory_id != factory_id:
                return ApiResponse.error(f'角色ID {role_id} 无效', 400)

        db.session.execute(factory_user_role.delete().where(factory_user_role.c.user_id == user_id))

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


@user_ns.route('/types')
class UserTypes(Resource):
    @jwt_required()
    @user_ns.response(200, '成功', user_types_response)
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
