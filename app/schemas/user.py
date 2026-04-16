from marshmallow import Schema, fields, validate
from app.models.user import User


class UserSchema(Schema):
    """用户序列化器 - 完整字段"""
    id = fields.Int()
    user_type = fields.Int()
    username = fields.Str()
    nickname = fields.Str()
    email = fields.Str()
    phone = fields.Str()
    avatar = fields.Str()
    openid = fields.Str()
    status = fields.Int()
    factory_id = fields.Int()
    create_time = fields.DateTime(format='%Y-%m-%d %H:%M:%S')
    update_time = fields.DateTime(format='%Y-%m-%d %H:%M:%S')
    last_login_time = fields.DateTime(format='%Y-%m-%d %H:%M:%S')


class UserLoginSchema(Schema):
    """登录返回的用户信息 - 只返回必要字段"""
    id = fields.Int()
    user_type = fields.Int()
    username = fields.Str()
    nickname = fields.Str()
    phone = fields.Str()
    avatar = fields.Str()
    status = fields.Int()
    factory_id = fields.Int()
    create_time = fields.DateTime(format='%Y-%m-%d %H:%M:%S')
    last_login_time = fields.DateTime(format='%Y-%m-%d %H:%M:%S')


class UserCreateSchema(Schema):
    """创建用户参数"""
    username = fields.Str(required=True, validate=validate.Length(min=3, max=50))
    password = fields.Str(required=True, validate=validate.Length(min=6, max=20), load_only=True)
    nickname = fields.Str(validate=validate.Length(max=50))
    phone = fields.Str(validate=validate.Length(max=20))
    user_type = fields.Int(required=True, validate=validate.OneOf([1, 2, 3, 4, 5]))
    factory_id = fields.Int()


class UserUpdateSchema(Schema):
    """更新用户参数"""
    nickname = fields.Str(validate=validate.Length(max=50))
    phone = fields.Str(validate=validate.Length(max=20))
    status = fields.Int(validate=validate.OneOf([0, 1]))


class UserResetPasswordSchema(Schema):
    """重置密码参数"""
    password = fields.Str(required=True, validate=validate.Length(min=6, max=20))