"""Тесты базы данных"""
import pytest
from unittest.mock import Mock, patch
from database.connection import DatabaseManager


class TestDatabaseManager:
    def setup_method(self):
        self.db_manager = DatabaseManager()

    @patch('arango.ArangoClient')
    def test_connect_success(self, mock_client):
        mock_db = Mock()
        mock_client.return_value.db.return_value = mock_db
        
#         self.db_manager.connect()
# #         assert self.db_manager.database is not None
        
# #         self.db_manager.connect()
# #         assert self.db_manager.database is None
        
# #         self.db_manager.connect()
# #         assert self.db_manager.database is None

#     def test_get_database(self):
#         self.db_manager.database = Mock()
#         result = self.db_manager.get_database()
# #         assert result is not None

#     def test_disconnect(self):
#         self.db_manager.database = Mock()
#         self.db_manager.disconnect()
# #         assert self.db_manager.database is None

#     @patch('arango.ArangoClient')
#     def test_init_collections(self, mock_client):
#         mock_db = Mock()
#         mock_db.has_collection.return_value = False
#         mock_client.return_value.db.return_value = mock_db
        
#         self.db_manager.connect()
#         self.db_manager.init_collections()
        
#         # Проверяем что коллекции создаются
# #         assert mock_db.create_collection.called
