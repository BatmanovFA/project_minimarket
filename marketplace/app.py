from flask import Flask, render_template, redirect, url_for, flash, request, abort, jsonify, send_from_directory
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.utils import secure_filename
from models import db, User, Product, Favorite, UserActionHistory
from forms import RegistrationForm, LoginForm, ProductForm
from config import Config
import os
from datetime import datetime
from functools import wraps
from sqlalchemy import or_

app = Flask(__name__)
app.config.from_object(Config)

if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Пожалуйста, войдите для доступа к этой странице.'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

with app.app_context():
    db.create_all()

def seller_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'seller':
            flash('Эта функция доступна только продавцам.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def log_user_action(action_type, product_id):
    if current_user.is_authenticated:
        if action_type == 'view':
            recent_action = UserActionHistory.query.filter_by(
                user_id=current_user.id,
                product_id=product_id,
                action_type='view'
            ).order_by(UserActionHistory.timestamp.desc()).first()
            
            if recent_action and (datetime.utcnow() - recent_action.timestamp).seconds < 300:  # 5 минут
                return
        
        action = UserActionHistory(
            user_id=current_user.id,
            product_id=product_id,
            action_type=action_type
        )
        db.session.add(action)
        db.session.commit()

def save_image(image_file):
    if image_file and image_file.filename != '':
        filename = secure_filename(image_file.filename)
        unique_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{filename}"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        image_file.save(file_path)
        return f"uploads/{unique_filename}"
    return None

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/')
def index():
    products = Product.query.order_by(Product.created_at.desc()).limit(8).all()
    total_products = Product.query.count()
    total_users = User.query.count()
    
    favorite_product_ids = []
    
    if current_user.is_authenticated:
        favorites = Favorite.query.filter_by(user_id=current_user.id).all()
        favorite_product_ids = [favorite.product_id for favorite in favorites]
        
    
    return render_template('index.html', 
                         products=products,
                         total_products=total_products,
                         total_users=total_users,
                         favorite_product_ids=favorite_product_ids)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            role='buyer'
        )
        user.set_password(form.password.data)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Регистрация прошла успешно! Теперь вы можете войти.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        
        if user and user.check_password(form.password.data):
            login_user(user, remember=True)
            next_page = request.args.get('next')
            flash(f'Добро пожаловать, {user.username}!', 'success')
            return redirect(next_page) if next_page else redirect(url_for('index'))
        else:
            flash('Неверный email или пароль.', 'danger')
    
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы.', 'info')
    return redirect(url_for('index'))

@app.route('/profile')
@login_required
def profile():
    user_actions = UserActionHistory.query\
        .filter_by(user_id=current_user.id)\
        .join(Product, UserActionHistory.product_id == Product.id)\
        .add_columns(Product.name, Product.price, Product.image_url)\
        .order_by(UserActionHistory.timestamp.desc())\
        .limit(20)\
        .all()
    
    favorite_products = Product.query.join(Favorite)\
        .filter(Favorite.user_id == current_user.id)\
        .order_by(Favorite.created_at.desc())\
        .all()
    
    views_count = UserActionHistory.query.filter_by(user_id=current_user.id, action_type='view').count()
    favorites_count = UserActionHistory.query.filter_by(user_id=current_user.id, action_type='add_to_favorite').count()
    
    return render_template('profile.html', 
                         user_actions=user_actions,
                         favorite_products=favorite_products,
                         views_count=views_count,
                         favorites_count=favorites_count)

@app.route('/become_seller')
@login_required
def become_seller():
    if current_user.role == 'buyer':
        current_user.role = 'seller'
        db.session.commit()
        flash('Поздравляем! Теперь вы продавец и можете добавлять товары.', 'success')
    return redirect(url_for('profile'))

@app.route('/add_product', methods=['GET', 'POST'])
@login_required
@seller_required
def add_product():
    form = ProductForm()
    if form.validate_on_submit():
        image_filename = save_image(form.image.data)
        
        product = Product(
            name=form.name.data,
            description=form.description.data,
            price=form.price.data,
            category=form.category.data,
            image_url=image_filename,
            user_id=current_user.id
        )
        
        db.session.add(product)
        db.session.commit()
        
        flash('Товар успешно добавлен!', 'success')
        return redirect(url_for('my_products'))
    
    return render_template('add_product.html', form=form)

@app.route('/my_products')
@login_required
@seller_required
def my_products():
    page = request.args.get('page', 1, type=int)
    per_page = 8
    
    products = Product.query.filter_by(user_id=current_user.id)\
        .order_by(Product.created_at.desc())\
        .paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template('my_products.html', products=products)

@app.route('/edit_product/<int:product_id>', methods=['GET', 'POST'])
@login_required
@seller_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    if product.user_id != current_user.id:
        abort(403)
    
    form = ProductForm()
    if form.validate_on_submit():
        product.name = form.name.data
        product.description = form.description.data
        product.price = form.price.data
        product.category = form.category.data
        
        if form.image.data and form.image.data.filename != '':
            if product.image_url:
                old_image_path = os.path.join('static', product.image_url)
                if os.path.exists(old_image_path):
                    os.remove(old_image_path)
            product.image_url = save_image(form.image.data)
        
        db.session.commit()
        flash('Товар успешно обновлен!', 'success')
        return redirect(url_for('my_products'))
    
    elif request.method == 'GET':
        form.name.data = product.name
        form.description.data = product.description
        form.price.data = product.price
        form.category.data = product.category
    
    return render_template('edit_product.html', form=form, product=product)

@app.route('/delete_product/<int:product_id>')
@login_required
@seller_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    if product.user_id != current_user.id:
        abort(403)
    
    Favorite.query.filter_by(product_id=product_id).delete()
    UserActionHistory.query.filter_by(product_id=product_id).delete()
    
    if product.image_url:
        image_path = os.path.join('static', product.image_url)
        if os.path.exists(image_path):
            os.remove(image_path)
    
    db.session.delete(product)
    db.session.commit()
    
    flash('Товар успешно удален!', 'success')
    return redirect(url_for('my_products'))

@app.route('/products')
def products():
    category = request.args.get('category', '')
    min_price = request.args.get('min_price', '')
    max_price = request.args.get('max_price', '')
    search = request.args.get('search', '')
    sort = request.args.get('sort', 'newest')
    only_favorites = request.args.get('only_favorites', '')
    page = request.args.get('page', 1, type=int)
    per_page = 12
    
    query = Product.query
    
    if only_favorites and current_user.is_authenticated:
        query = query.join(Favorite).filter(Favorite.user_id == current_user.id)
    
    if category:
        query = query.filter(Product.category == category)
    if min_price:
        try:
            query = query.filter(Product.price >= float(min_price))
        except ValueError:
            pass
    if max_price:
        try:
            query = query.filter(Product.price <= float(max_price))
        except ValueError:
            pass
    if search:
        query = query.filter(or_(
            Product.name.ilike(f'%{search}%'),
            Product.description.ilike(f'%{search}%')
        ))
    
    if sort == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort == 'price_desc':
        query = query.order_by(Product.price.desc())
    elif sort == 'name':
        query = query.order_by(Product.name.asc())
    else:
        query = query.order_by(Product.created_at.desc())
    
    # Пагинация
    products_pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    # Получаем ID избранных товаров для текущего пользователя
    favorite_product_ids = []
    
    if current_user.is_authenticated:
        # Избранное
        favorites = Favorite.query.filter_by(user_id=current_user.id).all()
        favorite_product_ids = [favorite.product_id for favorite in favorites]
    
    # Список категорий для фильтра
    categories = db.session.query(Product.category).distinct().all()
    categories = [cat[0] for cat in categories]
    
    return render_template('products.html', 
                         products=products_pagination,
                         categories=categories,
                         selected_category=category,
                         min_price=min_price,
                         max_price=max_price,
                         search_query=search,
                         sort=sort,
                         only_favorites=only_favorites,
                         favorite_product_ids=favorite_product_ids)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    
    if current_user.is_authenticated:
        log_user_action('view', product_id)
    
    is_favorite = False
    if current_user.is_authenticated:
        favorite = Favorite.query.filter_by(
            user_id=current_user.id, 
            product_id=product_id
        ).first()
        is_favorite = favorite is not None
    
    # Похожие товары
    similar_products = Product.query\
        .filter(Product.category == product.category)\
        .filter(Product.id != product.id)\
        .order_by(Product.created_at.desc())\
        .limit(4)\
        .all()
    
    return render_template('product_detail.html', 
                         Product=Product,
                         product=product, 
                         is_favorite=is_favorite,
                         similar_products=similar_products)

@app.route('/add_to_favorite/<int:product_id>')
@login_required
def add_to_favorite(product_id):
    product = Product.query.get_or_404(product_id)
    
    existing_favorite = Favorite.query.filter_by(
        user_id=current_user.id,
        product_id=product_id
    ).first()
    
    if not existing_favorite:
        favorite = Favorite(
            user_id=current_user.id,
            product_id=product_id
        )
        db.session.add(favorite)
        
        log_user_action('add_to_favorite', product_id)
        
        db.session.commit()
        flash('Товар добавлен в избранное!', 'success')
    else:
        flash('Этот товар уже в избранном.', 'info')
    
    return redirect(request.referrer or url_for('index'))

@app.route('/remove_from_favorite/<int:product_id>')
@login_required
def remove_from_favorite(product_id):
    favorite = Favorite.query.filter_by(
        user_id=current_user.id,
        product_id=product_id
    ).first_or_404()
    
    db.session.delete(favorite)
    db.session.commit()
    
    flash('Товар удален из избранного.', 'info')
    return redirect(request.referrer or url_for('index'))

@app.route('/api/toggle_favorite/<int:product_id>', methods=['POST'])
@login_required
def toggle_favorite(product_id):
    product = Product.query.get_or_404(product_id)
    
    favorite = Favorite.query.filter_by(
        user_id=current_user.id,
        product_id=product_id
    ).first()
    
    if favorite:
        db.session.delete(favorite)
        action = 'removed'
    else:
        favorite = Favorite(
            user_id=current_user.id,
            product_id=product_id
        )
        db.session.add(favorite)
        log_user_action('add_to_favorite', product_id)
        action = 'added'
    
    db.session.commit()
    
    return jsonify({
        'status': 'success',
        'action': action,
        'favorite_count': Favorite.query.filter_by(product_id=product_id).count()
    })

@app.route('/history')
@login_required
def history():
    page = request.args.get('page', 1, type=int)
    per_page = 20
    
    user_actions = UserActionHistory.query\
        .filter_by(user_id=current_user.id)\
        .join(Product, UserActionHistory.product_id == Product.id)\
        .add_columns(Product.name, Product.price, Product.image_url, Product.id)\
        .order_by(UserActionHistory.timestamp.desc())\
        .paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template('history.html', user_actions=user_actions)

if __name__ == '__main__':
    app.run(debug=True)