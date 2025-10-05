from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, FloatField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError, NumberRange
from models import User
from flask import current_app

class RegistrationForm(FlaskForm):
    username = StringField('Имя пользователя', 
                          validators=[DataRequired(), Length(min=2, max=64)])
    email = StringField('Email', 
                       validators=[DataRequired(), Email()])
    password = PasswordField('Пароль', 
                            validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('Повторите пароль', 
                             validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Зарегистрироваться')

    def validate_username(self, username):
        if current_app and hasattr(current_app, 'extensions') and 'sqlalchemy' in current_app.extensions:
            user = User.query.filter_by(username=username.data).first()
            if user:
                raise ValidationError('Это имя пользователя уже занято.')

    def validate_email(self, email):
        if current_app and hasattr(current_app, 'extensions') and 'sqlalchemy' in current_app.extensions:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('Этот email уже используется.')
    

class LoginForm(FlaskForm):
    email = StringField('Email', 
                       validators=[DataRequired(), Email()])
    password = PasswordField('Пароль', 
                            validators=[DataRequired()])
    submit = SubmitField('Войти')

class ProductForm(FlaskForm):
    name = StringField('Название товара', 
                      validators=[DataRequired(), Length(max=100)])
    description = TextAreaField('Описание', 
                               validators=[DataRequired(), Length(max=1000)])
    price = FloatField('Цена', 
                      validators=[DataRequired(), NumberRange(min=0.01, message='Цена должна быть больше 0')])
    category = SelectField('Категория', 
                          choices=[
                              ('', 'Выберите категорию'),
                              ('электроника', 'Электроника'),
                              ('одежда', 'Одежда'),
                              ('книги', 'Книги'),
                              ('дом и сад', 'Дом и сад'),
                              ('спорт', 'Спорт'),
                              ('другое', 'Другое')
                          ], 
                          validators=[DataRequired()])
    image = FileField('Изображение товара', 
                     validators=[FileAllowed(['jpg', 'png', 'jpeg', 'gif'], 'Только изображения!')])
    submit = SubmitField('Сохранить товар')
