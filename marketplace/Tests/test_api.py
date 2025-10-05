# test_api.py
import unittest
import json
from flask_testing import TestCase
from app import app, db
from models import User, Product, Favorite

class APITestCase(TestCase):
    def create_app(self):
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///test_api.db'
        app.config['SECRET_KEY'] = 'test-secret-key'
        app.config['WTF_CSRF_ENABLED'] = False
        return app

    def setUp(self):
        db.create_all()

        self.buyer = User(username='buyer', email='buyer@example.com', role='buyer')
        self.buyer.set_password('password')
        
        self.seller = User(username='seller', email='seller@example.com', role='seller')
        self.seller.set_password('password')
        
        db.session.add(self.buyer)
        db.session.add(self.seller)
        db.session.commit()

        self.product = Product(
            name='API Test Product',
            description='API Test Description',
            price=77.77,
            category='electronics',
            user_id=self.seller.id
        )
        db.session.add(self.product)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()

    def login_buyer(self):
        self.client.post('/login', data=dict(
            email='buyer@example.com',
            password='password'
        ))

    def test_toggle_favorite_api(self):
        self.login_buyer()
        response = self.client.post(f'/api/toggle_favorite/{self.product.id}')
        data = json.loads(response.data)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['action'], 'added')
        favorite = Favorite.query.filter_by(user_id=self.buyer.id, product_id=self.product.id).first()
        self.assertIsNotNone(favorite)

        response = self.client.post(f'/api/toggle_favorite/{self.product.id}')
        data = json.loads(response.data)
        self.assertEqual(data['action'], 'removed')

        favorite = Favorite.query.filter_by(user_id=self.buyer.id, product_id=self.product.id).first()
        self.assertIsNone(favorite)

    def test_api_authentication_required(self):
        response = self.client.post(f'/api/toggle_favorite/{self.product.id}')
        self.assertEqual(response.status_code, 302)
if __name__ == '__main__':
    unittest.main()