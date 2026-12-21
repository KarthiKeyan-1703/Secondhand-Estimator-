import os
import logging
from datetime import datetime
from bson import ObjectId
from pymongo import MongoClient
from django.conf import settings

logger = logging.getLogger(__name__)


class MongoDatabaseManager:
    """Thin wrapper around PyMongo with an in-memory fallback when MongoDB isn't running."""
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MongoDatabaseManager, cls).__new__(cls)
            cls._instance.client = None
            cls._instance.db = None
            cls._instance.in_memory_store = {
                'users': [],
                'products': [],
                'ai_analysis': [],
                'market_listings': [],
                'estimates': [],
                'estimate_history': [],
                'price_tracker': [],
                'api_logs': []
            }
            cls._instance.connect()
        return cls._instance

    def connect(self):
        uri = getattr(settings, 'MONGODB_URI', 'mongodb://localhost:27017/')
        db_name = getattr(settings, 'MONGODB_DB', 'secondhand_estimator')
        try:
            self.client = MongoClient(uri, serverSelectionTimeoutMS=2000)
            # Trigger server selection check
            self.client.admin.command('ping')
            self.db = self.client[db_name]
            logger.info(f"Connected to MongoDB '{db_name}'")
        except Exception as e:
            logger.warning(f"MongoDB unavailable ({e}); falling back to in-memory store")
            self.client = None
            self.db = None

    def is_connected(self):
        return self.db is not None

    def get_collection(self, collection_name):
        if self.is_connected():
            return self.db[collection_name]
        return None

    # CRUD operations with fallback
    def insert_one(self, collection_name, document):
        document = dict(document)
        if 'created_at' not in document:
            document['created_at'] = datetime.utcnow().isoformat()

        if self.is_connected():
            try:
                res = self.db[collection_name].insert_one(document)
                document['_id'] = str(res.inserted_id)
                document['id'] = document['_id']
                return document
            except Exception as e:
                logger.error(f"MongoDB insert error in {collection_name}: {e}")

        # Fallback in-memory insert
        if '_id' not in document or not document['_id']:
            document['_id'] = str(ObjectId())
        document['id'] = str(document['_id'])
        self.in_memory_store.setdefault(collection_name, []).append(document)
        return document

    def find(self, collection_name, query=None, limit=100, sort_key=None, sort_dir=-1):
        query = query or {}
        if self.is_connected():
            try:
                cursor = self.db[collection_name].find(query)
                if sort_key:
                    cursor = cursor.sort(sort_key, sort_dir)
                if limit:
                    cursor = cursor.limit(limit)
                results = []
                for doc in cursor:
                    doc['_id'] = str(doc['_id'])
                    doc['id'] = doc['_id']
                    results.append(doc)
                return results
            except Exception as e:
                logger.error(f"MongoDB find error in {collection_name}: {e}")

        # Fallback memory search
        items = self.in_memory_store.get(collection_name, [])
        filtered = []
        for doc in items:
            match = True
            for k, v in query.items():
                val = doc.get(k)
                if val is None and k == '_id':
                    val = doc.get('id')
                elif val is None and k == 'id':
                    val = doc.get('_id')
                if str(val) != str(v):
                    match = False
                    break
            if match:
                doc['_id'] = str(doc.get('_id', doc.get('id', '')))
                doc['id'] = doc['_id']
                filtered.append(doc)

        if sort_key:
            filtered.sort(key=lambda x: x.get(sort_key, ''), reverse=(sort_dir == -1))
        return filtered[:limit] if limit else filtered

    def find_one(self, collection_name, query):
        if self.is_connected():
            try:
                mongo_query = dict(query)
                if '_id' in mongo_query and isinstance(mongo_query['_id'], str) and len(mongo_query['_id']) == 24:
                    try:
                        mongo_query['_id'] = ObjectId(mongo_query['_id'])
                    except Exception:
                        pass
                doc = self.db[collection_name].find_one(mongo_query)
                if doc:
                    doc['_id'] = str(doc['_id'])
                    doc['id'] = doc['_id']
                    return doc
                return None
            except Exception as e:
                logger.error(f"MongoDB find_one error in {collection_name}: {e}")

        items = self.in_memory_store.get(collection_name, [])
        for doc in items:
            match = True
            for k, v in query.items():
                val = doc.get(k)
                if val is None and k == '_id':
                    val = doc.get('id')
                elif val is None and k == 'id':
                    val = doc.get('_id')
                if str(val) != str(v):
                    match = False
                    break
            if match:
                doc['_id'] = str(doc.get('_id', doc.get('id', '')))
                doc['id'] = doc['_id']
                return doc
        return None

    def delete_one(self, collection_name, query):
        if self.is_connected():
            try:
                mongo_query = dict(query)
                if '_id' in mongo_query and isinstance(mongo_query['_id'], str) and len(mongo_query['_id']) == 24:
                    try:
                        mongo_query['_id'] = ObjectId(mongo_query['_id'])
                    except Exception:
                        pass
                res = self.db[collection_name].delete_one(mongo_query)
                return res.deleted_count > 0
            except Exception as e:
                logger.error(f"MongoDB delete_one error in {collection_name}: {e}")

        items = self.in_memory_store.get(collection_name, [])
        for idx, doc in enumerate(items):
            match = True
            for k, v in query.items():
                if str(doc.get(k)) != str(v):
                    match = False
                    break
            if match:
                self.in_memory_store[collection_name].pop(idx)
                return True
        return False

    def log_api_call(self, service, success=True, error_message="", status_code=200, duration_ms=0.0):
        log_entry = {
            'service': service,
            'request_timestamp': datetime.utcnow().isoformat(),
            'success': success,
            'error_message': error_message,
            'status_code': status_code,
            'duration_ms': round(duration_ms, 2)
        }
        return self.insert_one('api_logs', log_entry)


db_manager = MongoDatabaseManager()
