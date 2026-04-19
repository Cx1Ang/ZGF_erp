from app.extensions import db
from app.models.base import BaseModel


class Size(BaseModel):
    __tablename__ = 'sys_size'

    name = db.Column(db.String(20), nullable=False, comment='尺码名称，如：S、M、L、XL、XXL')
    code = db.Column(db.String(20), nullable=False, comment='尺码编码，如：S、M、L、XL、XXL')
    factory_id = db.Column(db.Integer, default=0, comment='所属工厂ID，0为全局默认，大于0为工厂自定义')
    sort_order = db.Column(db.Integer, default=0, comment='排序，数字越小越靠前')
    status = db.Column(db.SmallInteger, default=1, comment='状态：1-启用，0-禁用')

    __table_args__ = (
        db.UniqueConstraint('factory_id', 'code', name='uk_factory_size_code'),
        {'comment': '尺码表'}
    )
