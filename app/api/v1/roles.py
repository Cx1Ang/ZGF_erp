from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.user import User
from app.models.role import Role, role_menu, factory_user_role
from app.models.menu import Menu
from app.utils.response import ApiResponse
from app.schemas.role import RoleSchema, RoleCreateSchema, RoleUpdateSchema, RoleAssignMenuSchema
from marshmallow import ValidationError

role_ns = Namespace('roles', description='角色管理')

# 初始化 Schema
role_schema = RoleSchema()
roles_schema = RoleSchema(many=True)
role_create_schema = RoleCreateSchema()
role_update_schema = RoleUpdateSchema()
role_assign_menu_schema = RoleAssignMenuSchema()

# 请求模型（用于 Swagger 文档）
role_create_model = role_ns.model('RoleCreate', {
    'name': fields.String(required=True, description='角色名称'),
    'code': fields.String(required=True, description='角色编码'),
    'description': fields.String(description='描述'),
    'sort_order': fields.Integer(description='排序')
})

role_update_model = role_ns.model('RoleUpdate', {
    'name': fields.String(description='角色名称'),
    'description': fields.String(description='描述'),
    'status': fields.Integer(description='状态: 0-禁用 1-启用'),
    'sort_order': fields.Integer(description='排序')
})

role_assign_menu_model = role_ns.model('RoleAssignMenu', {
    'menu_ids': fields.List(fields.Integer, required=True, description='菜单ID列表')
})


@role_ns.route('')
class RoleList(Resource):
    @jwt_required()
    def get(self):
        """获取角色列表（根据当前用户的工厂）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if not current_user:
            return ApiResponse.error('用户不存在')

        # 获取工厂ID
        if current_user.user_type == 1:
            # 公司内部人员：可以查看所有工厂的角色
            factory_id = request.args.get('factory_id', type=int)
            if not factory_id:
                return ApiResponse.error('请指定工厂ID')
        elif current_user.user_type == 2:
            # 工厂主体：查看自己工厂的角色
            factory_id = current_user.factory_id
        elif current_user.user_type == 3:
            # 工厂员工：查看所属工厂的角色
            factory_id = current_user.factory_id
        else:
            return ApiResponse.error('无权限查看角色列表')

        roles = Role.query.filter_by(factory_id=factory_id).order_by(Role.sort_order).all()
        return ApiResponse.success(roles_schema.dump(roles))

    @jwt_required()
    def post(self):
        """创建角色（工厂主体专用）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        # 只有工厂主体可以创建角色
        if current_user.user_type != 2:
            return ApiResponse.error('只有工厂主体可以创建角色', 403)

        try:
            data = role_create_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        factory_id = current_user.factory_id

        # 检查角色编码是否已存在
        existing_role = Role.query.filter_by(factory_id=factory_id, code=data['code']).first()
        if existing_role:
            return ApiResponse.error('角色编码已存在')

        # 检查角色名称是否已存在
        existing_name = Role.query.filter_by(factory_id=factory_id, name=data['name']).first()
        if existing_name:
            return ApiResponse.error('角色名称已存在')

        # 创建角色
        role = Role(
            factory_id=factory_id,
            name=data['name'],
            code=data['code'],
            description=data.get('description', ''),
            sort_order=data.get('sort_order', 0),
            status=1
        )
        role.save()

        return ApiResponse.success(role_schema.dump(role), '创建成功', 201)


@role_ns.route('/<int:role_id>')
class RoleDetail(Resource):
    @jwt_required()
    def get(self, role_id):
        """获取角色详情"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        role = Role.query.get(role_id)
        if not role:
            return ApiResponse.error('角色不存在')

        # 权限验证
        if current_user.user_type == 1:
            pass  # 公司内部人员可以查看
        elif current_user.user_type == 2:
            if role.factory_id != current_user.factory_id:
                return ApiResponse.error('无权限查看此角色', 403)
        else:
            return ApiResponse.error('无权限查看此角色', 403)

        return ApiResponse.success(role_schema.dump(role))

    @jwt_required()
    def put(self, role_id):
        """更新角色"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        # 只有工厂主体可以更新角色
        if current_user.user_type != 2:
            return ApiResponse.error('只有工厂主体可以更新角色', 403)

        role = Role.query.get(role_id)
        if not role:
            return ApiResponse.error('角色不存在')

        if role.factory_id != current_user.factory_id:
            return ApiResponse.error('无权限更新此角色', 403)

        try:
            data = role_update_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        if 'name' in data:
            # 检查名称是否重复
            existing = Role.query.filter_by(factory_id=role.factory_id, name=data['name']).first()
            if existing and existing.id != role_id:
                return ApiResponse.error('角色名称已存在')
            role.name = data['name']

        if 'description' in data:
            role.description = data['description']

        if 'status' in data:
            role.status = data['status']

        if 'sort_order' in data:
            role.sort_order = data['sort_order']

        role.save()

        return ApiResponse.success(role_schema.dump(role), '更新成功')

    @jwt_required()
    def delete(self, role_id):
        """删除角色"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        # 只有工厂主体可以删除角色
        if current_user.user_type != 2:
            return ApiResponse.error('只有工厂主体可以删除角色', 403)

        role = Role.query.get(role_id)
        if not role:
            return ApiResponse.error('角色不存在')

        if role.factory_id != current_user.factory_id:
            return ApiResponse.error('无权限删除此角色', 403)

        # 检查是否有用户关联此角色
        user_role_count = db.session.query(factory_user_role).filter_by(role_id=role_id).count()
        if user_role_count > 0:
            return ApiResponse.error(f'有 {user_role_count} 个用户关联此角色，无法删除')

        role.delete()

        return ApiResponse.success(message='删除成功')


@role_ns.route('/<int:role_id>/menus')
class RoleMenus(Resource):
    @jwt_required()
    def get(self, role_id):
        """获取角色的菜单权限"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        role = Role.query.get(role_id)
        if not role:
            return ApiResponse.error('角色不存在')

        # 权限验证
        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            if role.factory_id != current_user.factory_id:
                return ApiResponse.error('无权限查看', 403)
        else:
            return ApiResponse.error('无权限查看', 403)

        # 获取角色的菜单ID列表
        menu_ids = db.session.query(role_menu.c.menu_id).filter_by(role_id=role_id).all()
        menu_ids = [m[0] for m in menu_ids]

        return ApiResponse.success(menu_ids)

    @jwt_required()
    def put(self, role_id):
        """分配菜单权限给角色"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        # 只有工厂主体可以分配权限
        if current_user.user_type != 2:
            return ApiResponse.error('只有工厂主体可以分配权限', 403)

        role = Role.query.get(role_id)
        if not role:
            return ApiResponse.error('角色不存在')

        if role.factory_id != current_user.factory_id:
            return ApiResponse.error('无权限操作', 403)

        try:
            data = role_assign_menu_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        menu_ids = data['menu_ids']

        # 验证菜单是否存在且属于同一工厂
        for menu_id in menu_ids:
            menu = Menu.query.get(menu_id)
            if not menu:
                return ApiResponse.error(f'菜单ID {menu_id} 不存在')

        # 删除原有权限
        db.session.execute(role_menu.delete().where(role_menu.c.role_id == role_id))

        # 添加新权限
        for menu_id in menu_ids:
            db.session.execute(role_menu.insert().values(role_id=role_id, menu_id=menu_id))

        db.session.commit()

        return ApiResponse.success(message='权限分配成功')


@role_ns.route('/<int:role_id>/users')
class RoleUsers(Resource):
    @jwt_required()
    def get(self, role_id):
        """获取拥有该角色的用户列表"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        role = Role.query.get(role_id)
        if not role:
            return ApiResponse.error('角色不存在')

        # 权限验证
        if current_user.user_type == 1:
            pass
        elif current_user.user_type == 2:
            if role.factory_id != current_user.factory_id:
                return ApiResponse.error('无权限查看', 403)
        else:
            return ApiResponse.error('无权限查看', 403)

        # 查询拥有该角色的用户
        user_ids = db.session.query(factory_user_role.c.user_id).filter_by(role_id=role_id).all()
        user_ids = [u[0] for u in user_ids]

        from app.schemas.user import UserSchema
        user_schema = UserSchema()

        users = User.query.filter(User.id.in_(user_ids)).all() if user_ids else []

        return ApiResponse.success(user_schema.dump(users, many=True))
