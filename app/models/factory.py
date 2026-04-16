# 工厂模型
from app.extensions import db
from app.models.base import BaseModel
from datetime import datetime

# 工厂-客户关联表（多对多）
factory_customer = db.Table('sys_factory_customer',
                            db.Column('factory_id', db.Integer, db.ForeignKey('sys_factory.id'), primary_key=True, comment='工厂id'),
                            db.Column('user_id', db.Integer, db.ForeignKey('sys_user.id'), primary_key=True, comment='工厂客户id'),
                            db.Column('create_time', db.DateTime, default=db.func.current_timestamp(), comment='创建时间')
                            )

# 工厂-协作用户关联表（多对多）
factory_collaborator = db.Table('sys_factory_collaborator',
                                db.Column('factory_id', db.Integer, db.ForeignKey('sys_factory.id'), primary_key=True, comment='工厂id'),
                                db.Column('user_id', db.Integer, db.ForeignKey('sys_user.id'), primary_key=True, comment='工厂协作用户'),
                                db.Column('create_time', db.DateTime, default=db.func.current_timestamp(), comment='创建时间')
                                )


class Factory(BaseModel):
    """工厂表（租户）"""
    __tablename__ = 'sys_factory'
    __table_args__ = {'comment': '工厂表'}

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False, comment='工厂名称')
    code = db.Column(db.String(50), unique=True, nullable=False, comment='工厂编码')
    contact_person = db.Column(db.String(50), comment='联系人')
    contact_phone = db.Column(db.String(20), comment='联系电话')
    address = db.Column(db.String(255), comment='地址')
    status = db.Column(db.SmallInteger, default=1, comment='状态：1启用 0禁用')
    remark = db.Column(db.String(500), comment='备注')
    create_time = db.Column(db.DateTime, default=datetime.now, comment='创建时间')
    update_time = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now, comment='更新时间')

    # 关联关系
    customers = db.relationship('User', secondary=factory_customer, backref='factories_as_customer')
    collaborators = db.relationship('User', secondary=factory_collaborator, backref='factories_as_collaborator')
