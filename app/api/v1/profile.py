# 个人中心
from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db, bcrypt
from app.models.user import User
from app.utils.response import ApiResponse
from app.schemas.user import UserSchema
from app.schemas.profile import ProfileUpdateSchema, PasswordChangeSchema
from app.utils.logger import log_operation
from marshmallow import ValidationError

profile_ns = Namespace('profile', description='个人中心')

# 初始化 Schema
user_schema = UserSchema()
profile_update_schema = ProfileUpdateSchema()
password_change_schema = PasswordChangeSchema()

# 请求模型（用于 Swagger 文档）
profile_update_model = profile_ns.model('ProfileUpdate', {
    'nickname': fields.String(description='昵称'),
    'phone': fields.String(description='手机号'),
    'avatar': fields.String(description='头像URL')
})

password_change_model = profile_ns.model('PasswordChange', {
    'old_password': fields.String(required=True, description='旧密码'),
    'new_password': fields.String(required=True, description='新密码'),
    'confirm_password': fields.String(required=True, description='确认密码')
})


@profile_ns.route('/info')
class ProfileInfo(Resource):
    @jwt_required()
    def get(self):
        """获取个人信息"""
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)

        if not user:
            return ApiResponse.error('用户不存在')

        return ApiResponse.success(user_schema.dump(user))

    @jwt_required()
    @log_operation('修改个人信息')
    def put(self):
        """更新个人信息"""
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)

        if not user:
            return ApiResponse.error('用户不存在')

        try:
            data = profile_update_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        if 'nickname' in data:
            user.nickname = data['nickname']
        if 'phone' in data:
            user.phone = data['phone']
        if 'avatar' in data:
            user.avatar = data['avatar']

        user.save()

        return ApiResponse.success(user_schema.dump(user), '更新成功')


@profile_ns.route('/password')
class ChangePassword(Resource):
    @jwt_required()
    @log_operation('修改密码')
    def put(self):
        """修改密码"""
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)

        if not user:
            return ApiResponse.error('用户不存在')

        try:
            data = password_change_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        # 验证旧密码
        if not bcrypt.check_password_hash(user.password, data['old_password']):
            return ApiResponse.error('旧密码错误')

        # 验证新密码和确认密码是否一致
        if data['new_password'] != data['confirm_password']:
            return ApiResponse.error('两次输入的新密码不一致')

        # 验证新旧密码不能相同
        if data['old_password'] == data['new_password']:
            return ApiResponse.error('新密码不能与旧密码相同')

        # 更新密码
        user.password = bcrypt.generate_password_hash(data['new_password']).decode('utf-8')
        user.save()

        return ApiResponse.success(message='密码修改成功，请重新登录')


@profile_ns.route('/avatar')
class UploadAvatar(Resource):
    @jwt_required()
    @log_operation('上传头像')
    def post(self):
        """上传头像"""
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)

        if not user:
            return ApiResponse.error('用户不存在')

        # 检查是否有文件
        if 'file' not in request.files:
            return ApiResponse.error('请选择文件')

        file = request.files['file']

        if file.filename == '':
            return ApiResponse.error('请选择文件')

        # 检查文件类型
        allowed_extensions = {'png', 'jpg', 'jpeg', 'gif'}
        file_ext = file.filename.rsplit('.', 1)[-1].lower()

        if file_ext not in allowed_extensions:
            return ApiResponse.error('只支持 png、jpg、jpeg、gif 格式')

        # 生成文件名
        import os
        import uuid
        from datetime import datetime

        filename = f"{datetime.now().strftime('%Y%m%d')}_{uuid.uuid4().hex[:8]}.{file_ext}"

        # 确保目录存在
        upload_dir = 'uploads/avatar'
        os.makedirs(upload_dir, exist_ok=True)

        # 保存文件
        file_path = os.path.join(upload_dir, filename)
        file.save(file_path)

        # 更新用户头像
        avatar_url = f'/uploads/avatar/{filename}'
        user.avatar = avatar_url
        user.save()

        return ApiResponse.success({
            'avatar': avatar_url,
            'url': avatar_url
        }, '上传成功')


@profile_ns.route('/stats')
class ProfileStats(Resource):
    @jwt_required()
    def get(self):
        """获取个人统计数据"""
        user_id = int(get_jwt_identity())
        user = User.query.get(user_id)

        if not user:
            return ApiResponse.error('用户不存在')

        from app.models.log import OperationLog, LoginLog
        from sqlalchemy import func

        # 操作统计
        op_count = OperationLog.query.filter_by(user_id=user_id).count()

        # 登录统计
        login_count = LoginLog.query.filter_by(user_id=user_id, status=1).count()

        # 今日是否登录
        today = func.date(LoginLog.create_time) == func.current_date()
        today_login = LoginLog.query.filter(
            LoginLog.user_id == user_id,
            today,
            LoginLog.status == 1
        ).first() is not None

        return ApiResponse.success({
            'user_id': user.id,
            'username': user.username,
            'nickname': user.nickname,
            'phone': user.phone,
            'avatar': user.avatar,
            'user_type': user.user_type,
            'create_time': user.create_time.isoformat() if user.create_time else None,
            'last_login_time': user.last_login_time.isoformat() if user.last_login_time else None,
            'statistics': {
                'total_operations': op_count,
                'total_logins': login_count,
                'today_logined': today_login
            }
        })
