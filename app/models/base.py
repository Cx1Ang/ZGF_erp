# 模型基类
from app.extensions import db


class BaseModel(db.Model):
    """模型基类"""
    __abstract__ = True

    def save(self):
        """保存当前模型"""
        db.session.add(self)
        db.session.commit()
        return self

    def delete(self):
        """删除当前模型"""
        db.session.delete(self)
        db.session.commit()
        return True
