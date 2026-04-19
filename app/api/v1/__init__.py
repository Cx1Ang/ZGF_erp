from flask import Blueprint
from flask_restx import Api

# 导入并注册命名空间
from app.api.v1.auth import auth_ns
from app.api.v1.users import user_ns
from app.api.v1.roles import role_ns
from app.api.v1.menus import menu_ns
from app.api.v1.factories import factory_ns
from app.api.v1.logs import log_ns
from app.api.v1.profile import profile_ns
from app.api.v1.monitor import monitor_ns

bp = Blueprint('api_v1', __name__, url_prefix='/api/v1')
api = Api(bp, doc='/docs', title='ZGF-PC端API', version='1.0', description='ZGF-PC端 API 文档')
# 临时禁用文档，先测试接口
# api = Api(bp, doc=False, title='ZGF ERP PC端API', version='1.0')


api.add_namespace(auth_ns, path='/auth')
api.add_namespace(user_ns, path='/users')
api.add_namespace(role_ns, path='/roles')
api.add_namespace(menu_ns, path='/menus')
api.add_namespace(factory_ns, path='/factories')
api.add_namespace(log_ns, path='/logs')
api.add_namespace(profile_ns, path='/profile')
api.add_namespace(monitor_ns, path='/monitor')
