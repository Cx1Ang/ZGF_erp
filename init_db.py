from app import create_app
from app.extensions import db, bcrypt
from app.models.user import User
from app.models.factory import Factory

app = create_app()

with app.app_context():
    # 创建所有表
    db.create_all()
    print('✅ 数据库表创建成功')

    # 创建管理员
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            password=bcrypt.generate_password_hash('123456').decode('utf-8'),
            nickname='超级管理员',
            user_type=1,
            status=1
        )
        db.session.add(admin)
        db.session.commit()
        print('✅ 管理员创建成功 - admin/123456')
    else:
        print('⚠️ 管理员已存在')

    # 创建测试工厂
    factory = Factory.query.filter_by(code='TEST001').first()
    if not factory:
        factory = Factory(
            name='测试工厂',
            code='TEST001',
            contact_person='张三',
            contact_phone='13800138000',
            address='广东省深圳市南山区',
            status=1
        )
        db.session.add(factory)
        db.session.commit()
        print(f'✅ 测试工厂创建成功 - {factory.name}')

        # 创建工厂管理员
        factory_admin = User(
            username='factory_admin',
            password=bcrypt.generate_password_hash('123456').decode('utf-8'),
            nickname='工厂管理员',
            user_type=2,
            factory_id=factory.id,
            status=1
        )
        db.session.add(factory_admin)
        db.session.commit()
        print('✅ 工厂管理员创建成功 - factory_admin/123456')

        # 创建工厂员工
        employee = User(
            username='factory_employee',
            password=bcrypt.generate_password_hash('123456').decode('utf-8'),
            nickname='工厂员工',
            user_type=3,
            factory_id=factory.id,
            status=1
        )
        db.session.add(employee)
        db.session.commit()
        print('✅ 工厂员工创建成功 - factory_employee/123456')
    else:
        print('⚠️ 测试工厂已存在')

    print('🎉 初始化完成！')
