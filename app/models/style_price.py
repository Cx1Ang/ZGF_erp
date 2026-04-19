from app.extensions import db
from app.models.base import BaseModel


class StylePrice(BaseModel):
    __tablename__ = 'fab_style_price'
    __table_args__ = {'comment': '款号价格表'}

    style_id = db.Column(db.Integer, db.ForeignKey('fab_style.id'), nullable=False, comment='款号ID')
    price_type = db.Column(db.String(20), nullable=False,
                           comment='价格类型：customer-客户价，internal-内部价，outsourced-外发价，button-钉扣价，other-其他')
    price = db.Column(db.Numeric(10, 2), nullable=False, comment='价格')
    effective_date = db.Column(db.Date, nullable=False, comment='生效日期')
    remark = db.Column(db.String(255), comment='备注')

    style = db.relationship('Style', backref='prices')
