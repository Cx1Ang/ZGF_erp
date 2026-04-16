from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt_identity, jwt_required
from app.extensions import bcrypt
from app.models.user import User
from app.utils.response import ApiResponse
from app.utils.logger import log_login
from datetime import datetime
from app.schemas.user import UserLoginSchema

auth_ns = Namespace('auth', description='认证管理')

# 初始化 Schema
user_login_schema = UserLoginSchema()

# 请求模型
login_model = auth_ns.model('Login', {
    'username': fields.String(required=True, description='用户名'),
    'password': fields.String(required=True, description='密码')
})


@auth_ns.route('/login')
class Login(Resource):
    @auth_ns.expect(login_model)
    def post(self):
        """PC端用户名密码登录"""
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')

        # 查询用户
        user = User.query.filter_by(username=username).first()

        # 验证用户
        if not user:
            log_login(username, 'pc', 0, '用户名不存在')
            return ApiResponse.error('用户名或密码错误')

        if not bcrypt.check_password_hash(user.password, password):
            log_login(username, 'pc', 0, '密码错误', user.id)
            return ApiResponse.error('用户名或密码错误')

        if user.status != 1:
            log_login(username, 'pc', 0, '账号已被禁用', user.id)
            return ApiResponse.error('账号已被禁用')

        # 更新最后登录时间
        user.last_login_time = datetime.now()
        user.save()

        # 记录登录日志
        log_login(username, 'pc', 1, user_id=user.id)

        # 生成token
        access_token = create_access_token(identity=str(user.id))
        # refresh_token = create_refresh_token(identity=str(user.id))

        # 使用 Schema 序列化用户信息
        user_info = user_login_schema.dump(user)
        # print(user_info)

        return ApiResponse.success({
            'access_token': access_token,
            # 'refresh_token': refresh_token,
            'user_info': user_info
        })


@auth_ns.route('/refresh')
class RefreshToken(Resource):
    @jwt_required(refresh=True)
    def post(self):
        """刷新token"""
        user_id = get_jwt_identity()
        access_token = create_access_token(identity=user_id)
        return ApiResponse.success({'access_token': access_token})


@auth_ns.route('/userinfo')
class UserInfo(Resource):
    @jwt_required()
    def get(self):
        """获取当前用户信息"""
        user_id = get_jwt_identity()
        user = User.query.get(user_id)

        if not user:
            return ApiResponse.error('用户不存在')

        # 使用 Schema 序列化用户信息
        user_info = user_login_schema.dump(user)

        return ApiResponse.success(user_info)
