# test_utils.py
import pytest
from app import seller_required
from flask import Flask
from functools import wraps
from unittest.mock import Mock, patch


class TestDecorators:
    def test_seller_required_decorator(self):
        mock_func = Mock(return_value='success')
        
        decorated_func = seller_required(mock_func)
        
        with patch('app.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.role = 'seller'
            
            result = decorated_func()
            assert result == 'success'
            mock_func.assert_called_once()
    
    def test_seller_required_buyer(self):
        mock_func = Mock()
        decorated_func = seller_required(mock_func)
        
        with patch('app.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.role = 'buyer'
            
            with patch('app.flash') as mock_flash:
                with patch('app.redirect') as mock_redirect:
                    with patch('app.url_for') as mock_url_for:
                        mock_redirect.return_value = 'redirected'
                        mock_url_for.return_value = '/'
                        
                        result = decorated_func()
                        
                        assert result == 'redirected'
                        mock_flash.assert_called_once()
                        mock_func.assert_not_called()
    
    def test_seller_required_unauthenticated(self):
        mock_func = Mock()
        decorated_func = seller_required(mock_func)
        
        with patch('app.current_user') as mock_user:
            mock_user.is_authenticated = False
            
            with patch('app.flash') as mock_flash:
                with patch('app.redirect') as mock_redirect:
                    with patch('app.url_for') as mock_url_for:
                        mock_redirect.return_value = 'redirected'
                        mock_url_for.return_value = '/'
                        
                        result = decorated_func()
                        
                        assert result == 'redirected'
                        mock_flash.assert_called_once()
                        mock_func.assert_not_called()