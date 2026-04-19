from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.user import User
from app.models.log import OperationLog, LoginLog
from app.utils.response import ApiResponse
from app.schemas.log import OperationLogSchema, LoginLogSchema
# 导入共享模型
from app.api.v1.shared_models import get_shared_models

log_ns = Namespace('logs', description='日志管理')

# 获取通用响应模型
shared = get_shared_models(log_ns)
base_response = shared['base_response']
error_response = shared['error_response']
unauthorized_response = shared['unauthorized_response']
forbidden_response = shared['forbidden_response']

# ========== 查询参数 ==========
operation_log_query_parser = log_ns.parser()
operation_log_query_parser.add_argument('page', type=int, default=1, location='args', help='页码')
operation_log_query_parser.add_argument('page_size', type=int, default=10, location='args', help='每页数量')
operation_log_query_parser.add_argument('username', type=str, location='args', help='用户名（模糊查询）')
operation_log_query_parser.add_argument('operation', type=str, location='args', help='操作描述（模糊查询）')
operation_log_query_parser.add_argument('status', type=int, location='args', help='状态 (0:失败,1:成功)',
                                        choices=[0, 1])
operation_log_query_parser.add_argument('start_time', type=str, location='args', help='开始时间（YYYY-MM-DD）')
operation_log_query_parser.add_argument('end_time', type=str, location='args', help='结束时间（YYYY-MM-DD）')

login_log_query_parser = log_ns.parser()
login_log_query_parser.add_argument('page', type=int, default=1, location='args', help='页码')
login_log_query_parser.add_argument('page_size', type=int, default=10, location='args', help='每页数量')
login_log_query_parser.add_argument('username', type=str, location='args', help='用户名（模糊查询）')
login_log_query_parser.add_argument('login_type', type=str, location='args',
                                    help='登录类型 (pc:电脑端, miniapp:小程序)', choices=['pc', 'miniapp'])
login_log_query_parser.add_argument('status', type=int, location='args', help='状态 (0:失败,1:成功)', choices=[0, 1])
login_log_query_parser.add_argument('start_time', type=str, location='args', help='开始时间（YYYY-MM-DD）')
login_log_query_parser.add_argument('end_time', type=str, location='args', help='结束时间（YYYY-MM-DD）')

# ========== 响应模型 ==========
operation_log_item_model = log_ns.model('OperationLogItem', {
    'id': fields.Integer(description='日志ID'),
    'user_id': fields.Integer(description='操作用户ID'),
    'username': fields.String(description='操作用户名'),
    'factory_id': fields.Integer(description='所属工厂ID'),
    'operation': fields.String(description='操作描述'),
    'method': fields.String(description='请求方法'),
    'url': fields.String(description='请求URL'),
    'params': fields.String(description='请求参数'),
    'ip': fields.String(description='IP地址'),
    'duration': fields.Integer(description='执行耗时(ms)'),
    'status': fields.Integer(description='状态: 1-成功 0-失败'),
    'error_msg': fields.String(description='错误信息'),
    'create_time': fields.String(description='操作时间')
})

login_log_item_model = log_ns.model('LoginLogItem', {
    'id': fields.Integer(description='日志ID'),
    'user_id': fields.Integer(description='用户ID'),
    'username': fields.String(description='用户名'),
    'login_type': fields.String(description='登录类型: pc-电脑端 miniapp-小程序'),
    'ip': fields.String(description='IP地址'),
    'status': fields.Integer(description='状态: 1-成功 0-失败'),
    'error_msg': fields.String(description='错误信息'),
    'create_time': fields.String(description='登录时间')
})

log_list_data = log_ns.model('LogListData', {
    'items': fields.List(fields.Raw, description='数据列表'),
    'total': fields.Integer(description='总数'),
    'page': fields.Integer(description='当前页'),
    'page_size': fields.Integer(description='每页数量'),
    'pages': fields.Integer(description='总页数')
})

stats_data = log_ns.model('StatsData', {
    'today_operation_count': fields.Integer(description='今日操作次数'),
    'today_login_count': fields.Integer(description='今日登录次数'),
    'today_success_login': fields.Integer(description='今日成功登录次数'),
    'today_fail_login': fields.Integer(description='今日失败登录次数')
})

log_list_response = log_ns.clone('LogListResponse', base_response, {
    'data': fields.Nested(log_list_data)
})

stats_response = log_ns.clone('StatsResponse', base_response, {
    'data': fields.Nested(stats_data)
})

# 初始化 Schema
operation_log_schema = OperationLogSchema()
operation_logs_schema = OperationLogSchema(many=True)
login_log_schema = LoginLogSchema()
login_logs_schema = LoginLogSchema(many=True)


@log_ns.route('/operation')
class OperationLogList(Resource):
    @jwt_required()
    @log_ns.expect(operation_log_query_parser)
    @log_ns.response(200, '成功', log_list_response)
    @log_ns.response(401, '未登录', unauthorized_response)
    def get(self):
        """获取操作日志列表"""
        args = operation_log_query_parser.parse_args()

        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if not current_user:
            return ApiResponse.error('用户不存在')

        page = args['page']
        page_size = args['page_size']
        username = args.get('username', '')
        operation = args.get('operation', '')
        status = args.get('status')
        start_time = args.get('start_time', '')
        end_time = args.get('end_time', '')

        query = OperationLog.query

        # 权限过滤
        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            query = query.filter_by(factory_id=current_user.factory_id)
        elif current_user.user_type == 3:
            query = query.filter_by(user_id=current_user.id)
        else:
            query = query.filter_by(user_id=current_user.id)

        if username:
            query = query.filter(OperationLog.username.like(f'%{username}%'))
        if operation:
            query = query.filter(OperationLog.operation.like(f'%{operation}%'))
        if status is not None:
            query = query.filter_by(status=status)
        if start_time:
            query = query.filter(OperationLog.create_time >= start_time)
        if end_time:
            query = query.filter(OperationLog.create_time <= end_time)

        pagination = query.order_by(OperationLog.id.desc()).paginate(
            page=page, per_page=page_size, error_out=False
        )

        return ApiResponse.success({
            'items': operation_logs_schema.dump(pagination.items),
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        })


@log_ns.route('/operation/<int:log_id>')
class OperationLogDetail(Resource):
    @jwt_required()
    @log_ns.response(200, '成功', base_response)
    @log_ns.response(404, '日志不存在', error_response)
    @log_ns.response(403, '无权限', forbidden_response)
    def get(self, log_id):
        """获取操作日志详情"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        log = OperationLog.query.get(log_id)
        if not log:
            return ApiResponse.error('日志不存在')

        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            if log.factory_id != current_user.factory_id:
                return ApiResponse.error('无权限查看', 403)
        else:
            if log.user_id != current_user.id:
                return ApiResponse.error('无权限查看', 403)

        return ApiResponse.success(operation_log_schema.dump(log))


@log_ns.route('/login')
class LoginLogList(Resource):
    @jwt_required()
    @log_ns.expect(login_log_query_parser)
    @log_ns.response(200, '成功', log_list_response)
    @log_ns.response(401, '未登录', unauthorized_response)
    def get(self):
        """获取登录日志列表"""
        args = login_log_query_parser.parse_args()

        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if not current_user:
            return ApiResponse.error('用户不存在')

        page = args['page']
        page_size = args['page_size']
        username = args.get('username', '')
        login_type = args.get('login_type', '')
        status = args.get('status')
        start_time = args.get('start_time', '')
        end_time = args.get('end_time', '')

        query = LoginLog.query

        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            query = query.filter_by(factory_id=current_user.factory_id)
        else:
            query = query.filter_by(user_id=current_user.id)

        if username:
            query = query.filter(LoginLog.username.like(f'%{username}%'))
        if login_type:
            query = query.filter_by(login_type=login_type)
        if status is not None:
            query = query.filter_by(status=status)
        if start_time:
            query = query.filter(LoginLog.create_time >= start_time)
        if end_time:
            query = query.filter(LoginLog.create_time <= end_time)

        pagination = query.order_by(LoginLog.id.desc()).paginate(
            page=page, per_page=page_size, error_out=False
        )

        return ApiResponse.success({
            'items': login_logs_schema.dump(pagination.items),
            'total': pagination.total,
            'page': page,
            'page_size': page_size,
            'pages': pagination.pages
        })


@log_ns.route('/login/<int:log_id>')
class LoginLogDetail(Resource):
    @jwt_required()
    @log_ns.response(200, '成功', base_response)
    @log_ns.response(404, '日志不存在', error_response)
    @log_ns.response(403, '无权限', forbidden_response)
    def get(self, log_id):
        """获取登录日志详情"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        log = LoginLog.query.get(log_id)
        if not log:
            return ApiResponse.error('日志不存在')

        if current_user.user_type == 1:
            pass
        else:
            if log.user_id != current_user.id:
                return ApiResponse.error('无权限查看', 403)

        return ApiResponse.success(login_log_schema.dump(log))


@log_ns.route('/stats')
class LogStats(Resource):
    @jwt_required()
    @log_ns.response(200, '成功', stats_response)
    @log_ns.response(401, '未登录', unauthorized_response)
    def get(self):
        """获取日志统计"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if not current_user:
            return ApiResponse.error('用户不存在')

        from sqlalchemy import func

        query_op = OperationLog.query
        query_login = LoginLog.query

        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            query_op = query_op.filter_by(factory_id=current_user.factory_id)
            query_login = query_login.filter_by(factory_id=current_user.factory_id)
        else:
            query_op = query_op.filter_by(user_id=current_user.id)
            query_login = query_login.filter_by(user_id=current_user.id)

        today = func.date(OperationLog.create_time) == func.current_date()
        today_op_count = query_op.filter(today).count()

        today_login_count = query_login.filter(today).count()
        today_success_login = query_login.filter(today, LoginLog.status == 1).count()
        today_fail_login = query_login.filter(today, LoginLog.status == 0).count()

        return ApiResponse.success({
            'today_operation_count': today_op_count,
            'today_login_count': today_login_count,
            'today_success_login': today_success_login,
            'today_fail_login': today_fail_login
        })
