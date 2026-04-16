from flask_restx import Namespace, Resource, fields
from flask import request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.extensions import db
from app.models.user import User
from app.models.menu import Menu
from app.utils.response import ApiResponse
from app.schemas.menu import MenuSchema, MenuCreateSchema, MenuUpdateSchema
from marshmallow import ValidationError

menu_ns = Namespace('menus', description='菜单管理')

# 初始化 Schema
menu_schema = MenuSchema()
menus_schema = MenuSchema(many=True)
menu_create_schema = MenuCreateSchema()
menu_update_schema = MenuUpdateSchema()

# 请求模型（用于 Swagger 文档）
menu_create_model = menu_ns.model('MenuCreate', {
    'parent_id': fields.Integer(description='父菜单ID'),
    'name': fields.String(required=True, description='菜单名称'),
    'path': fields.String(description='路由路径'),
    'component': fields.String(description='组件路径'),
    'permission': fields.String(description='权限标识'),
    'type': fields.Integer(required=True, description='类型: 0-目录 1-菜单 2-按钮'),
    'icon': fields.String(description='图标'),
    'sort_order': fields.Integer(description='排序')
})

menu_update_model = menu_ns.model('MenuUpdate', {
    'parent_id': fields.Integer(description='父菜单ID'),
    'name': fields.String(description='菜单名称'),
    'path': fields.String(description='路由路径'),
    'component': fields.String(description='组件路径'),
    'permission': fields.String(description='权限标识'),
    'type': fields.Integer(description='类型'),
    'icon': fields.String(description='图标'),
    'sort_order': fields.Integer(description='排序'),
    'status': fields.Integer(description='状态: 0-禁用 1-启用')
})


def build_menu_tree(menus, parent_id=0):
    """构建菜单树"""
    tree = []
    for menu in menus:
        if menu.parent_id == parent_id:
            children = build_menu_tree(menus, menu.id)
            menu_dict = menu_schema.dump(menu)
            if children:
                menu_dict['children'] = children
            tree.append(menu_dict)
    return tree


@menu_ns.route('')
class MenuList(Resource):
    @jwt_required()
    def get(self):
        """获取菜单列表（树形结构）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if not current_user:
            return ApiResponse.error('用户不存在')

        # 只有公司内部人员和工厂主体可以查看菜单
        if current_user.user_type not in [1, 2]:
            return ApiResponse.error('无权限查看菜单', 403)

        # 获取所有菜单（按排序）
        menus = Menu.query.order_by(Menu.sort_order).all()

        # 构建树形结构
        menu_tree = build_menu_tree(menus)

        return ApiResponse.success(menu_tree)

    @jwt_required()
    def post(self):
        """创建菜单（仅公司内部人员）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        # 只有公司内部人员可以创建菜单
        if current_user.user_type != 1:
            return ApiResponse.error('只有管理员可以创建菜单', 403)

        try:
            data = menu_create_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        # 检查父菜单是否存在
        if data.get('parent_id', 0) != 0:
            parent_menu = Menu.query.get(data['parent_id'])
            if not parent_menu:
                return ApiResponse.error('父菜单不存在')

        # 创建菜单
        menu = Menu(
            parent_id=data.get('parent_id', 0),
            name=data['name'],
            path=data.get('path', ''),
            component=data.get('component', ''),
            permission=data.get('permission', ''),
            type=data['type'],
            icon=data.get('icon', ''),
            sort_order=data.get('sort_order', 0),
            status=1
        )
        menu.save()

        return ApiResponse.success(menu_schema.dump(menu), '创建成功', 201)


@menu_ns.route('/<int:menu_id>')
class MenuDetail(Resource):
    @jwt_required()
    def get(self, menu_id):
        """获取菜单详情"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type not in [1, 2]:
            return ApiResponse.error('无权限查看', 403)

        menu = Menu.query.get(menu_id)
        if not menu:
            return ApiResponse.error('菜单不存在')

        return ApiResponse.success(menu_schema.dump(menu))

    @jwt_required()
    def put(self, menu_id):
        """更新菜单（仅公司内部人员）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type != 1:
            return ApiResponse.error('只有管理员可以更新菜单', 403)

        menu = Menu.query.get(menu_id)
        if not menu:
            return ApiResponse.error('菜单不存在')

        try:
            data = menu_update_schema.load(request.get_json())
        except ValidationError as e:
            return ApiResponse.error(str(e.messages), 400)

        if 'parent_id' in data:
            # 检查父菜单是否存在
            if data['parent_id'] != 0:
                parent_menu = Menu.query.get(data['parent_id'])
                if not parent_menu:
                    return ApiResponse.error('父菜单不存在')
                # 检查是否将父菜单设为自己的子菜单
                if data['parent_id'] == menu.id:
                    return ApiResponse.error('不能将父菜单设为自己')
            menu.parent_id = data['parent_id']

        if 'name' in data:
            menu.name = data['name']
        if 'path' in data:
            menu.path = data['path']
        if 'component' in data:
            menu.component = data['component']
        if 'permission' in data:
            menu.permission = data['permission']
        if 'type' in data:
            menu.type = data['type']
        if 'icon' in data:
            menu.icon = data['icon']
        if 'sort_order' in data:
            menu.sort_order = data['sort_order']
        if 'status' in data:
            menu.status = data['status']

        menu.save()

        return ApiResponse.success(menu_schema.dump(menu), '更新成功')

    @jwt_required()
    def delete(self, menu_id):
        """删除菜单（仅公司内部人员）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type != 1:
            return ApiResponse.error('只有管理员可以删除菜单', 403)

        menu = Menu.query.get(menu_id)
        if not menu:
            return ApiResponse.error('菜单不存在')

        # 检查是否有子菜单
        children_count = Menu.query.filter_by(parent_id=menu_id).count()
        if children_count > 0:
            return ApiResponse.error(f'请先删除子菜单（共 {children_count} 个）')

        # 检查是否有角色关联此菜单
        from app.models.role import role_menu
        role_count = db.session.query(role_menu).filter_by(menu_id=menu_id).count()
        if role_count > 0:
            return ApiResponse.error(f'有 {role_count} 个角色关联此菜单，无法删除')

        menu.delete()

        return ApiResponse.success(message='删除成功')


@menu_ns.route('/tree')
class MenuTree(Resource):
    @jwt_required()
    def get(self):
        """获取菜单树（用于角色分配权限）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if current_user.user_type not in [1, 2]:
            return ApiResponse.error('无权限查看', 403)

        menus = Menu.query.filter_by(status=1).order_by(Menu.sort_order).all()
        menu_tree = build_menu_tree(menus)

        return ApiResponse.success(menu_tree)


@menu_ns.route('/user-menus')
class UserMenus(Resource):
    @jwt_required()
    def get(self):
        """获取当前用户的菜单（用于前端渲染）"""
        current_user_id = int(get_jwt_identity())
        current_user = User.query.get(current_user_id)

        if not current_user:
            return ApiResponse.error('用户不存在')

        # 根据用户类型返回不同菜单
        if current_user.user_type == 1:
            # 公司内部人员：返回所有菜单
            menus = Menu.query.filter_by(status=1).order_by(Menu.sort_order).all()
        elif current_user.user_type == 2:
            # 工厂主体：返回所有菜单
            menus = Menu.query.filter_by(status=1).order_by(Menu.sort_order).all()
        elif current_user.user_type == 3:
            # 工厂员工：返回角色关联的菜单
            from app.models.role import factory_user_role, role_menu

            # 获取用户的角色ID列表
            role_ids = db.session.query(factory_user_role.c.role_id).filter_by(
                user_id=current_user.id
            ).all()
            role_ids = [r[0] for r in role_ids]

            if role_ids:
                # 获取角色关联的菜单ID
                menu_ids = db.session.query(role_menu.c.menu_id).filter(
                    role_menu.c.role_id.in_(role_ids)
                ).all()
                menu_ids = list(set([m[0] for m in menu_ids]))
                menus = Menu.query.filter(
                    Menu.id.in_(menu_ids),
                    Menu.status == 1
                ).order_by(Menu.sort_order).all()
            else:
                menus = []
        else:
            # 客户和协作用户：暂无菜单
            menus = []

        menu_tree = build_menu_tree(menus)

        return ApiResponse.success(menu_tree)
