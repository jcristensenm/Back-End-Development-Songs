from . import app
import os
import json
import pymongo
from flask import jsonify, request, make_response, abort, url_for  # noqa; F401
from pymongo import MongoClient
from bson import json_util
from pymongo.errors import OperationFailure
from pymongo.results import InsertOneResult
from bson.objectid import ObjectId
import sys
from bson.json_util import dumps
from http import HTTPStatus

SITE_ROOT = os.path.realpath(os.path.dirname(__file__))
json_url = os.path.join(SITE_ROOT, "data", "songs.json")
songs_list: list = json.load(open(json_url))

# client = MongoClient(
#     f"mongodb://{app.config['MONGO_USERNAME']}:{app.config['MONGO_PASSWORD']}@localhost")
mongodb_service = os.environ.get('MONGODB_SERVICE')
mongodb_username = os.environ.get('MONGODB_USERNAME')
mongodb_password = os.environ.get('MONGODB_PASSWORD')
mongodb_port = os.environ.get('MONGODB_PORT')

print(f'The value of MONGODB_SERVICE is: {mongodb_service}')

if mongodb_service == None:
    app.logger.error('Missing MongoDB server in the MONGODB_SERVICE variable')
    # abort(500, 'Missing MongoDB server in the MONGODB_SERVICE variable')
    sys.exit(1)

if mongodb_username and mongodb_password:
    url = f"mongodb://{mongodb_username}:{mongodb_password}@{mongodb_service}"
else:
    url = f"mongodb://{mongodb_service}"


print(f"connecting to url: {url}")

try:
    client = MongoClient(url)
except OperationFailure as e:
    app.logger.error(f"Authentication error: {str(e)}")

db = client.songs
db.songs.drop()
db.songs.insert_many(songs_list)

def parse_json(data):
    return json.loads(json_util.dumps(data))

######################################################################
# INSERT CODE HERE
######################################################################
@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "OK"}), 200

@app.route('/count', methods=['GET'])
def count():
    return jsonify({"count": len(songs_list)}), 200    

@app.route('/song', methods=['GET'])
def song():
    # Query all songs from MongoDB
    all_songs = list(db.songs.find({}))

    # Convert BSON → JSON using your helper
    json_songs = parse_json(all_songs)

    # Return JSON result
    return jsonify({"songs": json_songs}), 200

@app.route("/song/<int:id>", methods=["GET"])
def get_song_by_id(id):
    # Search in MongoDB by id
    song = db.songs.find_one({"id": id})

    # If song not found → return 404 error
    if not song:
        return jsonify({"message": f"song with id {id} not found"}), 404

    # Convert MongoDB BSON → standard JSON
    song_json = json.loads(json_util.dumps(song))

    # Return song with HTTP 200 OK
    return jsonify(song_json), 200

@app.route("/song", methods=["POST"])
def create_song():
    # Extract JSON from request body
    song = request.get_json()

    if not song:
        return jsonify({"message": "Invalid JSON body"}), HTTPStatus.BAD_REQUEST

    # Check if song with this id already exists
    existing_song = db.songs.find_one({"id": song.get("id")})

    if existing_song:
        return (
            jsonify({"message": f"song with id {song['id']} already present"}),
            HTTPStatus.FOUND,   # 302
        )

    # Insert new song into MongoDB
    db.songs.insert_one(song)

    # Convert inserted song to JSON (handles ObjectId)
    inserted_json = json.loads(json_util.dumps(song))

    return jsonify(inserted_json), HTTPStatus.CREATED

@app.route("/song/<int:id>", methods=["PUT"])
def update_song(id):
    # Extract JSON from request body
    song_data = request.get_json()

    if not song_data:
        return jsonify({"message": "Invalid JSON body"}), HTTPStatus.BAD_REQUEST

    # Find the song by id
    existing_song = db.songs.find_one({"id": id})

    if not existing_song:
        return jsonify({"message": "song not found"}), HTTPStatus.NOT_FOUND
        

    # Update the song with new data
    db.songs.update_one({"id": id}, {"$set": song_data})

    # Retrieve updated song
    updated_song = db.songs.find_one({"id": id})
    updated_json = json.loads(json_util.dumps(updated_song))

    return jsonify(updated_json), HTTPStatus.OK

@app.route("/song/<int:id>", methods=["DELETE"])
def delete_song(id):
    # Delete the song by id
    result = db.songs.delete_one({"id": id})

    # If no song was deleted → return 404
    if result.deleted_count == 0:
        return jsonify({"message": "song not found"}), HTTPStatus.NOT_FOUND

    # If deleted → return 204 No Content
    return "", HTTPStatus.NO_CONTENT

# Run the Flask application
if __name__ == '__main__':
    app.run(debug=True)
