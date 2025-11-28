import dns.resolver
from pymongo.mongo_client import MongoClient
from pymongo.server_api import ServerApi
from dotenv import load_dotenv
import os
import pathlib
import certifi

# Override DNS resolver
dns.resolver.default_resolver = dns.resolver.Resolver()
dns.resolver.default_resolver.nameservers = ['8.8.8.8', '1.1.1.1']

#load MONGO_URI
dotenv_path = pathlib.Path(__file__).resolve().parents[1] / ".env"
load_dotenv(dotenv_path)
MONGO_URI = os.getenv("MONGO_URI")

client = MongoClient(MONGO_URI, server_api=ServerApi('1'), tlsCAFile=certifi.where())

# xuất các data
db = client["chatbot"]
users_collection = db["users"]
chats_collection = db["chats"]
messages_collection = db["messages"]




