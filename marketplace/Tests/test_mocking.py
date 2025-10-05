# test_mocking.py
import pytest
from unittest.mock import Mock, patch, MagicMock
from flask import url_for
from models import User, Product
from app import app, save_image, log_user_action

class TestMocking:
    def test_save_image_no_file(self):
        result = save_image(None)
        assert result is None
        
        mock_file = Mock()
        mock_file.filename = ''
        result = save_image(mock_file)
        assert result is None
    
    @patch('app.db.session')
    @patch('app.datetime')
    def test_log_user_action(self, mock_datetime, mock_db_session):
        from app import log_user_action
        
        mock_now = Mock()
        mock_datetime.utcnow.return_value = mock_now
        

        with patch('app.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.id = 1
            
            with patch('app.UserActionHistory.query') as mock_query:
                mock_filter = mock_query.filter_by.return_value
                mock_order = mock_filter.order_by.return_value
                mock_order.first.return_value = None
                
                log_user_action('view', 1)
                
                mock_db_session.add.assert_called_once()
                mock_db_session.commit.assert_called_once()
    
    @patch('app.db.session')
    def test_log_user_action_recent_exists(self, mock_db_session):
        """Test user action logging when recent action exists"""
        from app import log_user_action
        
        with patch('app.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.id = 1
            
            with patch('app.UserActionHistory.query') as mock_query:
                mock_filter = mock_query.filter_by.return_value
                mock_order = mock_filter.order_by.return_value
                mock_recent_action = Mock()
                mock_recent_action.timestamp = Mock()
                mock_order.first.return_value = mock_recent_action
                
                with patch('app.datetime') as mock_datetime:
                    mock_now = Mock()
                    mock_datetime.utcnow.return_value = mock_now
                    mock_diff = Mock()
                    mock_diff.seconds = 100
                    mock_now.__sub__ = Mock(return_value=mock_diff)
                    
                    log_user_action('view', 1)
                    
                    mock_db_session.add.assert_not_called()
    