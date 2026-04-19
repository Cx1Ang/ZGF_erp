from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from app.extensions import bcrypt
from app.models.user import User
from app.utils.response import ApiResponse
from app.schemas.user import UserLoginSchema
from app.utils.logger import log_login
from datetime import datetime
# 导入通用响应模型
from app.api.v1.shared_models import get_shared_models

auth_ns = Namespace('auth', description='认证管理')

# 获取通用响应模型
shared = get_shared_models(auth_ns)

base_response = shared['base_response']
error_response = shared['error_response']
unauthorized_response = shared['unauthorized_response']
forbidden_response = shared['forbidden_response']

# ========== 请求模型 ==========
login_request_model = auth_ns.model('LoginRequest', {
    'username': fields.String(required=True, description='用户名', example='admin'),
    'password': fields.String(required=True, description='密码', example='123456')
})

# ========== 响应模型 ==========
user_info_model = auth_ns.model('UserInfo', {
    'id': fields.Integer(description='用户ID'),
    'user_type': fields.Integer(description='用户类型: 1-内部人员 2-工厂 3-员工 4-客户 5-协作用户'),
    'username': fields.String(description='用户名'),
    'nickname': fields.String(description='昵称'),
    'phone': fields.String(description='手机号'),
    'avatar': fields.String(description='头像'),
    'status': fields.Integer(description='状态: 0-禁用 1-启用'),
    'factory_id': fields.Integer(description='工厂ID'),
    'create_time': fields.String(description='创建时间'),
    'last_login_time': fields.String(description='最后登录时间')
})

login_response_data = auth_ns.model('LoginResponseData', {
    'access_token': fields.String(description='访问令牌（有效期1小时）'),
    'refresh_token': fields.String(description='刷新令牌（有效期30天）'),
    'user_info': fields.Nested(user_info_model, description='用户信息')
})

refresh_response_data = auth_ns.model('RefreshResponseData', {
    'access_token': fields.String(description='新的访问令牌')
})

login_response = auth_ns.clone('LoginResponse', base_response, {
    'data': fields.Nested(login_response_data)
})

refresh_response = auth_ns.clone('RefreshResponse', base_response, {
    'data': fields.Nested(refresh_response_data)
})

user_info_response = auth_ns.clone('UserInfoResponse', base_response, {
    'data': fields.Nested(user_info_model)
})


@auth_ns.route('/login')
class Login(Resource):
    @auth_ns.expect(login_request_model)
    @auth_ns.response(200, '登录成功', login_response)
    @auth_ns.response(400, '用户名或密码错误', error_response)
    @auth_ns.response(401, '账号已被禁用', unauthorized_response)
    def post(self):
        """PC端用户名密码登录"""
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')

        user = User.query.filter_by(username=username).first()

        if not user:
            log_login(username, 'pc', 0, '用户名不存在')
            return ApiResponse.error('用户名不存在')

        if not bcrypt.check_password_hash(user.password, password):
            log_login(username, 'pc', 0, '密码错误', user.id)
            return ApiResponse.error('密码错误')

        if user.status != 1:
            log_login(username, 'pc', 0, '账号已被禁用', user.id)
            return ApiResponse.error('账号已被禁用')

        user.last_login_time = datetime.now()
        user.save()

        log_login(username, 'pc', 1, user_id=user.id)

        access_token = create_access_token(identity=str(user.id))
        refresh_token = create_refresh_token(identity=str(user.id))

        user_schema = UserLoginSchema()
        user_info = user_schema.dump(user)

        return ApiResponse.success({
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user_info': user_info
        })


@auth_ns.route('/refresh')
class RefreshToken(Resource):
    @jwt_required(refresh=True)
    @auth_ns.response(200, '刷新成功', refresh_response)
    @auth_ns.response(401, 'refresh_token无效或已过期', unauthorized_response)
    def post(self):
        """刷新access_token"""
        user_id = get_jwt_identity()
        access_token = create_access_token(identity=user_id)
        return ApiResponse.success({'access_token': access_token})


@auth_ns.route('/userinfo')
class UserInfo(Resource):
    @jwt_required()
    @auth_ns.response(200, '获取成功', user_info_response)
    @auth_ns.response(401, '未登录或token无效', unauthorized_response)
    def get(self):
        """获取当前登录用户的信息"""
        user_id = get_jwt_identity()
        user = User.query.get(user_id)

        if not user:
            return ApiResponse.error('用户不存在')

        user_schema = UserLoginSchema()
        return ApiResponse.success(user_schema.dump(user))


@auth_ns.route('/logout')
class Logout(Resource):
    @jwt_required()
    @auth_ns.response(200, '登出成功', base_response)
    def post(self):
        """登出（清除前端存储的token即可）"""
        return ApiResponse.success(message='登出成功')
