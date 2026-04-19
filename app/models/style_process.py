from app.extensions import db
from app.models.base import BaseModel


class StyleProcess(BaseModel):
    __tablename__ = 'fab_style_process'
    __table_args__ = {'comment': '款号工艺表'}

    style_id = db.Column(db.Integer, db.ForeignKey('fab_style.id'), nullable=False, comment='款号ID')
    process_type = db.Column(db.String(20), nullable=False, comment='工艺类型：embroidery-刺绣，print-印花，other-其他')
    process_name = db.Column(db.String(50), comment='工艺名称，如：电脑刺绣、丝网印花')
    remark = db.Column(db.String(255), comment='备注')
    style = db.relationship('Style', backref='processes')
