# 用户模型
from app.extensions import db
from app.models.base import BaseModel
from datetime import datetime


class User(BaseModel):
    __tablename__ = 'sys_user'
    __table_args__ = {'comment': '用户表'}

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(20), unique=True, nullable=False, comment='用户名/账号')
    password = db.Column(db.String(255), nullable=False, comment='密码')
    nickname = db.Column(db.String(20), comment='真实姓名')
    phone = db.Column(db.String(20), comment='手机号码')
    user_type = db.Column(db.SmallInteger, nullable=False,
                          comment='用户类型:1、平台内部，2、工厂主体，3、工厂员工，4、工厂客户，5、工厂协作用户')
    avatar = db.Column(db.String(255), comment='头像')
    openid = db.Column(db.String(100), comment='微信openid（小程序用）')
    status = db.Column(db.SmallInteger, default=1, comment='状态：1启用 0禁用')
    last_login_time = db.Column(db.DateTime, comment='最后登录时间')
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    remark = db.Column(db.String(500), comment='备注')
    create_time = db.Column(db.DateTime, default=datetime.now, comment='创建时间')
    update_time = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    factory_id = db.Column(db.Integer, db.ForeignKey('sys_factory.id'), comment='所属工厂ID')
    factory = db.relationship('Factory', foreign_keys=[factory_id], backref='employees')

