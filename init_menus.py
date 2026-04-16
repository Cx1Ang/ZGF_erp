from app import create_app
from app.extensions import db
from app.models.menu import Menu

app = create_app()

with app.app_context():
    # 初始化菜单数据
    menus = [
        # 系统管理（目录）
        {'parent_id': 0, 'name': '系统管理', 'path': '/system', 'component': 'Layout', 'type': 0, 'icon': 'system',
         'sort_order': 1},
        {'parent_id': 1, 'name': '用户管理', 'path': '/system/user', 'component': 'system/user/index',
         'permission': 'system:user:list', 'type': 1, 'icon': 'user', 'sort_order': 1},
        {'parent_id': 2, 'name': '用户查询', 'path': '', 'component': '', 'permission': 'system:user:query', 'type': 2,
         'icon': '', 'sort_order': 1},
        {'parent_id': 2, 'name': '用户新增', 'path': '', 'component': '', 'permission': 'system:user:add', 'type': 2,
         'icon': '', 'sort_order': 2},
        {'parent_id': 2, 'name': '用户编辑', 'path': '', 'component': '', 'permission': 'system:user:edit', 'type': 2,
         'icon': '', 'sort_order': 3},
        {'parent_id': 2, 'name': '用户删除', 'path': '', 'component': '', 'permission': 'system:user:delete', 'type': 2,
         'icon': '', 'sort_order': 4},
        {'parent_id': 1, 'name': '角色管理', 'path': '/system/role', 'component': 'system/role/index',
         'permission': 'system:role:list', 'type': 1, 'icon': 'role', 'sort_order': 2},
        {'parent_id': 1, 'name': '菜单管理', 'path': '/system/menu', 'component': 'system/menu/index',
         'permission': 'system:menu:list', 'type': 1, 'icon': 'menu', 'sort_order': 3},
        {'parent_id': 1, 'name': '工厂管理', 'path': '/system/factory', 'component': 'system/factory/index',
         'permission': 'system:factory:list', 'type': 1, 'icon': 'factory', 'sort_order': 4},

        # 订单管理（目录）
        {'parent_id': 0, 'name': '订单管理', 'path': '/order', 'component': 'Layout', 'type': 0, 'icon': 'order',
         'sort_order': 2},
        {'parent_id': 10, 'name': '订单列表', 'path': '/order/list', 'component': 'order/list/index',
         'permission': 'order:list:view', 'type': 1, 'icon': 'list', 'sort_order': 1},
        {'parent_id': 10, 'name': '订单详情', 'path': '/order/detail', 'component': 'order/detail/index',
         'permission': 'order:detail:view', 'type': 1, 'icon': 'detail', 'sort_order': 2},
    ]

    for menu_data in menus:
        existing = Menu.query.filter_by(name=menu_data['name']).first()
        if not existing:
            menu = Menu(**menu_data)
            db.session.add(menu)

    db.session.commit()
    print('✅ 菜单数据初始化完成')
