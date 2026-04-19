from flask_restx import Namespace, Resource, fields
from flask_jwt_extended import jwt_required
from app.utils.response import ApiResponse
import psutil
import platform
from datetime import datetime

monitor_ns = Namespace('monitor', description='服务监控')

# 导入共享模型
from app.api.v1.shared_models import get_shared_models

shared = get_shared_models(monitor_ns)

base_response = shared['base_response']
error_response = shared['error_response']
unauthorized_response = shared['unauthorized_response']
forbidden_response = shared['forbidden_response']

# ========== 响应模型 ==========
system_info_model = monitor_ns.model('SystemInfo', {
    'hostname': fields.String(description='主机名'),
    'os_name': fields.String(description='操作系统名称'),
    'os_version': fields.String(description='操作系统版本'),
    'python_version': fields.String(description='Python版本'),
    'server_time': fields.String(description='服务器时间')
})

cpu_info_model = monitor_ns.model('CpuInfo', {
    'percent': fields.Float(description='CPU总使用率(%)'),
    'core_count': fields.Integer(description='CPU核心数'),
    'per_core_percent': fields.List(fields.Float, description='每个核心的使用率(%)')
})

memory_info_model = monitor_ns.model('MemoryInfo', {
    'total': fields.Integer(description='总内存(字节)'),
    'total_display': fields.String(description='总内存(格式化)'),
    'used': fields.Integer(description='已用内存(字节)'),
    'used_display': fields.String(description='已用内存(格式化)'),
    'free': fields.Integer(description='空闲内存(字节)'),
    'free_display': fields.String(description='空闲内存(格式化)'),
    'percent': fields.Float(description='内存使用率(%)')
})

disk_info_model = monitor_ns.model('DiskInfo', {
    'total': fields.Integer(description='总磁盘(字节)'),
    'total_display': fields.String(description='总磁盘(格式化)'),
    'used': fields.Integer(description='已用磁盘(字节)'),
    'used_display': fields.String(description='已用磁盘(格式化)'),
    'free': fields.Integer(description='空闲磁盘(字节)'),
    'free_display': fields.String(description='空闲磁盘(格式化)'),
    'percent': fields.Float(description='磁盘使用率(%)')
})

service_info_model = monitor_ns.model('ServiceInfo', {
    'start_time': fields.String(description='服务启动时间'),
    'uptime_seconds': fields.Integer(description='运行时长(秒)'),
    'uptime_display': fields.String(description='运行时长(格式化)')
})

monitor_data_model = monitor_ns.model('MonitorData', {
    'system': fields.Nested(system_info_model, description='系统信息'),
    'cpu': fields.Nested(cpu_info_model, description='CPU信息'),
    'memory': fields.Nested(memory_info_model, description='内存信息'),
    'disk': fields.Nested(disk_info_model, description='磁盘信息'),
    'service': fields.Nested(service_info_model, description='服务信息')
})

monitor_response = monitor_ns.clone('MonitorResponse', base_response, {
    'data': fields.Nested(monitor_data_model)
})

simple_response = monitor_ns.clone('SimpleResponse', base_response, {
    'data': fields.Raw()
})

# 记录服务启动时间
SERVICE_START_TIME = datetime.now()


def format_bytes(bytes_value):
    """格式化字节大小"""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_value < 1024.0:
            return f"{bytes_value:.1f}{unit}"
        bytes_value /= 1024.0
    return f"{bytes_value:.1f}PB"


def format_uptime(seconds):
    """格式化运行时间"""
    days = seconds // 86400
    hours = (seconds % 86400) // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if days > 0:
        return f"{days}天{hours}小时{minutes}分钟"
    elif hours > 0:
        return f"{hours}小时{minutes}分钟"
    elif minutes > 0:
        return f"{minutes}分钟"
    else:
        return f"{secs}秒"


@monitor_ns.route('/info')
class MonitorInfo(Resource):
    @jwt_required()
    @monitor_ns.response(200, '成功', monitor_response)
    @monitor_ns.response(401, '未登录', unauthorized_response)
    def get(self):
        """获取服务监控信息（CPU、内存、磁盘、系统信息）"""

        # CPU 信息
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_core_count = psutil.cpu_count()
        per_cpu_percent = psutil.cpu_percent(interval=1, percpu=True)

        # 内存信息
        memory = psutil.virtual_memory()

        # 磁盘信息（根目录）
        disk = psutil.disk_usage('/')

        # 系统信息
        hostname = platform.node()
        os_name = platform.system()
        os_version = platform.release()
        python_version = platform.python_version()

        # 服务运行时间
        uptime_seconds = int((datetime.now() - SERVICE_START_TIME).total_seconds())
        uptime_display = format_uptime(uptime_seconds)

        data = {
            'system': {
                'hostname': hostname,
                'os_name': os_name,
                'os_version': os_version,
                'python_version': python_version,
                'server_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            },
            'cpu': {
                'percent': round(cpu_percent, 1),
                'core_count': cpu_core_count,
                'per_core_percent': [round(p, 1) for p in per_cpu_percent]
            },
            'memory': {
                'total': memory.total,
                'total_display': format_bytes(memory.total),
                'used': memory.used,
                'used_display': format_bytes(memory.used),
                'free': memory.free,
                'free_display': format_bytes(memory.free),
                'percent': round(memory.percent, 1)
            },
            'disk': {
                'total': disk.total,
                'total_display': format_bytes(disk.total),
                'used': disk.used,
                'used_display': format_bytes(disk.used),
                'free': disk.free,
                'free_display': format_bytes(disk.free),
                'percent': round(disk.percent, 1)
            },
            'service': {
                'start_time': SERVICE_START_TIME.strftime('%Y-%m-%d %H:%M:%S'),
                'uptime_seconds': uptime_seconds,
                'uptime_display': uptime_display
            }
        }

        return ApiResponse.success(data)


@monitor_ns.route('/cpu')
class CpuMonitor(Resource):
    @jwt_required()
    @monitor_ns.response(200, '成功', simple_response)
    @monitor_ns.response(401, '未登录', unauthorized_response)
    def get(self):
        """获取CPU使用率"""
        cpu_percent = psutil.cpu_percent(interval=1)
        per_cpu_percent = psutil.cpu_percent(interval=1, percpu=True)

        return ApiResponse.success({
            'percent': round(cpu_percent, 1),
            'core_count': psutil.cpu_count(),
            'per_core_percent': [round(p, 1) for p in per_cpu_percent]
        })


@monitor_ns.route('/memory')
class MemoryMonitor(Resource):
    @jwt_required()
    @monitor_ns.response(200, '成功', simple_response)
    @monitor_ns.response(401, '未登录', unauthorized_response)
    def get(self):
        """获取内存使用情况"""
        memory = psutil.virtual_memory()

        return ApiResponse.success({
            'total': memory.total,
            'total_display': format_bytes(memory.total),
            'used': memory.used,
            'used_display': format_bytes(memory.used),
            'free': memory.free,
            'free_display': format_bytes(memory.free),
            'percent': round(memory.percent, 1)
        })


@monitor_ns.route('/disk')
class DiskMonitor(Resource):
    @jwt_required()
    @monitor_ns.response(200, '成功', simple_response)
    @monitor_ns.response(401, '未登录', unauthorized_response)
    def get(self):
        """获取磁盘使用情况"""
        disk = psutil.disk_usage('/')

        return ApiResponse.success({
            'total': disk.total,
            'total_display': format_bytes(disk.total),
            'used': disk.used,
            'used_display': format_bytes(disk.used),
            'free': disk.free,
            'free_display': format_bytes(disk.free),
            'percent': round(disk.percent, 1)
        })


@monitor_ns.route('/system')
class SystemMonitor(Resource):
    @jwt_required()
    @monitor_ns.response(200, '成功', simple_response)
    @monitor_ns.response(401, '未登录', unauthorized_response)
    def get(self):
        """获取系统信息"""
        return ApiResponse.success({
            'hostname': platform.node(),
            'os_name': platform.system(),
            'os_version': platform.release(),
            'python_version': platform.python_version(),
            'server_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })
