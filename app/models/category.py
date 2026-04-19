from app.extensions import db
from app.models.base import BaseModel


class Category(BaseModel):
    __tablename__ = 'sys_category'

    name = db.Column(db.String(50), nullable=False, comment='分类名称，如：上衣、裤子、裙子、外套')
    parent_id = db.Column(db.Integer, default=0, comment='父分类ID，0为顶级分类')
    code = db.Column(db.String(50), nullable=False, comment='分类编码，如：TOP、PANTS、SKIRT')
    factory_id = db.Column(db.Integer, default=0, comment='所属工厂ID，0为全局默认，大于0为工厂自定义')
    sort_order = db.Column(db.Integer, default=0, comment='排序，数字越小越靠前')
    status = db.Column(db.SmallInteger, default=1, comment='状态：1-启用，0-禁用')

    __table_args__ = (
        db.UniqueConstraint('factory_id', 'code', name='uk_factory_category_code'),
        {'comment': '分类表'}
    )
