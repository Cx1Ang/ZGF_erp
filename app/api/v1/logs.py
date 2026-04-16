from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.user import User
from app.models.log import OperationLog, LoginLog
from app.utils.response import ApiResponse
from app.schemas.log import OperationLogSchema, LoginLogSchema

log_ns = Namespace('logs', description='日志管理')

# 初始化 Schema
operation_log_schema = OperationLogSchema()
operation_logs_schema = OperationLogSchema(many=True)
login_log_schema = LoginLogSchema()
login_logs_schema = LoginLogSchema(many=True)


@log_ns.route('/operation')
class OperationLogList(Resource):
    @jwt_required()
    def get(self):
        """获取操作日志列表"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if not current_user:
            return ApiResponse.error('用户不存在')

        # 分页参数
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        username = request.args.get('username', '', type=str)
        operation = request.args.get('operation', '', type=str)
        status = request.args.get('status', type=int)
        start_time = request.args.get('start_time', '', type=str)
        end_time = request.args.get('end_time', '', type=str)

        query = OperationLog.query

        # 权限过滤
        if current_user.user_type == 1:
            # 公司内部人员：查看所有日志
            pass
        elif current_user.user_type == 2:
            # 工厂主体：查看自己工厂的日志
            query = query.filter_by(factory_id=current_user.factory_id)
        elif current_user.user_type == 3:
            # 工厂员工：查看自己的日志
            query = query.filter_by(user_id=current_user.id)
        else:
            query = query.filter_by(user_id=current_user.id)

        # 条件过滤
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
    def get(self, log_id):
        """获取操作日志详情"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        log = OperationLog.query.get(log_id)
        if not log:
            return ApiResponse.error('日志不存在')

        # 权限验证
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
    def get(self):
        """获取登录日志列表"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if not current_user:
            return ApiResponse.error('用户不存在')

        # 分页参数
        page = request.args.get('page', 1, type=int)
        page_size = request.args.get('page_size', 10, type=int)
        username = request.args.get('username', '', type=str)
        login_type = request.args.get('login_type', '', type=str)
        status = request.args.get('status', type=int)
        start_time = request.args.get('start_time', '', type=str)
        end_time = request.args.get('end_time', '', type=str)

        query = LoginLog.query

        # 权限过滤
        if current_user.user_type == 1:
            # 公司内部人员：查看所有日志
            pass
        elif current_user.user_type == 2:
            # 工厂主体：查看自己工厂的日志
            query = query.filter_by(factory_id=current_user.factory_id)
        else:
            # 员工：查看自己的日志
            query = query.filter_by(user_id=current_user.id)

        # 条件过滤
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
    def get(self, log_id):
        """获取登录日志详情"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        log = LoginLog.query.get(log_id)
        if not log:
            return ApiResponse.error('日志不存在')

        # 权限验证
        if current_user.user_type == 1:
            pass
        else:
            if log.user_id != current_user.id:
                return ApiResponse.error('无权限查看', 403)

        return ApiResponse.success(login_log_schema.dump(log))


@log_ns.route('/stats')
class LogStats(Resource):
    @jwt_required()
    def get(self):
        """获取日志统计"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if not current_user:
            return ApiResponse.error('用户不存在')

        from sqlalchemy import func

        query_op = OperationLog.query
        query_login = LoginLog.query

        # 权限过滤
        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            query_op = query_op.filter_by(factory_id=current_user.factory_id)
            query_login = query_login.filter_by(factory_id=current_user.factory_id)
        else:
            query_op = query_op.filter_by(user_id=current_user.id)
            query_login = query_login.filter_by(user_id=current_user.id)

        # 今日操作日志数
        today = func.date(OperationLog.create_time) == func.current_date()
        today_op_count = query_op.filter(today).count()

        # 今日登录日志数
        today_login_count = query_login.filter(today).count()

        # 今日成功登录数
        today_success_login = query_login.filter(today, LoginLog.status == 1).count()

        # 今日失败登录数
        today_fail_login = query_login.filter(today, LoginLog.status == 0).count()

        return ApiResponse.success({
            'today_operation_count': today_op_count,
            'today_login_count': today_login_count,
            'today_success_login': today_success_login,
            'today_fail_login': today_fail_login
        })
