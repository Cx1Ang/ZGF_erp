from app.extensions import db
from app.models.base import BaseModel


class Color(BaseModel):
    __tablename__ = 'fab_color'

    name = db.Column(db.String(50), nullable=False, comment='颜色名称，工厂内叫法，如：子色')
    actual_name = db.Column(db.String(50), nullable=False, comment='实际颜色名称，布料上标准名称，如：紫色')
    code = db.Column(db.String(50), nullable=False, comment='颜色编码，工厂内唯一，如：PURPLE01')
    factory_id = db.Column(db.Integer, default=0, comment='所属工厂ID，0为全局默认，大于0为工厂自定义')
    sort_order = db.Column(db.Integer, default=0, comment='排序，数字越小越靠前')
    status = db.Column(db.SmallInteger, default=1, comment='状态：1-启用，0-禁用')
    remark = db.Column(db.String(255), comment='备注信息')

    __table_args__ = (
        db.UniqueConstraint('factory_id', 'code', name='uk_factory_color_code'),
        {'comment': '颜色表'}
    )
