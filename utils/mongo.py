import os
from pymongo import MongoClient
from dotenv import load_dotenv
try:
    from .config import get_secret
except ImportError:
    from config import get_secret

# Check if we are running locally (no 'GOOGLE_CLOUD_PROJECT' environment variable).
if not os.getenv('GOOGLE_CLOUD_PROJECT'):
    # Load environment variables from a .env file for local development
    load_dotenv()
    # Use local MongoDB connection
    mongo_uri = "mongodb://localhost:27017"
else:
    # Retrieve MongoDB credentials and details from environment variables
    mongo_user = get_secret('MONGO_USER')
    mongo_password = get_secret('MONGO_PASSWORD')
    mongo_url = get_secret('MONGO_URL')

    # Construct the MongoDB connection string for the remote database
    mongo_uri = f"mongodb+srv://{mongo_user}:{mongo_password}@{mongo_url}"


'''
mongo_uri = os.getenv("MONGO_URI")

client = MongoClient(mongo_uri)
db = client["PlantConnectome"]
server_info = client.server_info()
print("✅ Connected to MongoDB Version:", server_info["version"])
'''
#Connect to the specific database
client = MongoClient(os.getenv("MONGODB_URI") or mongo_uri)
db = client.PlantConnectome
