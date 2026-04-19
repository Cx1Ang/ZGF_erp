from app.extensions import db
from app.models.base import BaseModel


class StyleElastic(BaseModel):
    __tablename__ = 'fab_style_elastic'
    __table_args__ = {'comment': '款号橡筋明细表'}

    style_id = db.Column(db.Integer, db.ForeignKey('fab_style.id'), nullable=False, comment='款号ID')
    size_id = db.Column(db.Integer, db.ForeignKey('sys_size.id'), comment='尺码ID，可为空表示均码')
    elastic_type = db.Column(db.String(50), nullable=False, comment='橡筋种类，如：2cm宽橡筋、3cm宽橡筋')
    elastic_length = db.Column(db.Numeric(10, 2), nullable=False, comment='橡筋长度(厘米)')
    quantity = db.Column(db.Integer, default=1, comment='数量，如需要几条橡筋')
    remark = db.Column(db.String(255), comment='备注')

    style = db.relationship('Style', backref='elastics')
    size = db.relationship('Size', backref='style_elastics')
