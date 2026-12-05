from flask import Flask, request
import sqlite3
import database

app = Flask(__name__)

def validate_scope(data):

    discord_user_id = data.get("discord_user_id")
    discord_guild_id = data.get("discord_guild_id")
    campaign_id = data.get("campaign_id")

    if not isinstance(discord_user_id, str) or not discord_user_id.strip():
        raise ValueError("A valid discord_user_id is required.")

    if not isinstance(discord_guild_id, str) or not discord_guild_id.strip():
        raise ValueError("A valid discord_guild_id is required.")

    if isinstance(campaign_id, str) and campaign_id.isascii() and campaign_id.isdigit():
        campaign_id = int(campaign_id)

    if type(campaign_id) is not int or campaign_id <= 0:
        raise ValueError("A valid campaign_id is required.")

    return (
        discord_user_id.strip(),
        discord_guild_id.strip(),
        campaign_id
    )

@app.route("/health", methods=["GET"])
def health():
    return {"status": "online"}, 200

@app.route("/entries", methods=["POST"])
def create_entry():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "A valid JSON body is required."}, 400

    try:
        user_id, guild_id, campaign_id = validate_scope(data)

        title = data.get("title")
        content = data.get("content")

        if not isinstance(title, str):
            raise ValueError("Title must be a string.")

        if not isinstance(content, str):
            raise ValueError("Content must be a string.")

        entry_id = database.create_entry(
            user_id,
            guild_id,
            campaign_id,
            title,
            content
        )

        return {
            "message": "Journal entry created successfully.",
            "entry_id": entry_id
        }, 201

    except (ValueError, sqlite3.IntegrityError) as error:
        return {"error": str(error)}, 400
    
@app.route("/entries/<int:entry_id>", methods=["GET"])
def get_entry(entry_id):

    try:
        user_id, guild_id, campaign_id = validate_scope(
            request.args
        )

        entry = database.get_entry(
            entry_id,
            user_id,
            guild_id,
            campaign_id
        )

        if entry is None:
            return {"error": "Journal entry not found."}, 404

        return {"entry": entry}, 200

    except ValueError as error:
        return {"error": str(error)}, 400
@app.route("/entries", methods=["GET"])

def get_entries():

    try:
        user_id, guild_id, campaign_id = validate_scope(
            request.args
        )

        entries = database.get_entries(
            user_id,
            guild_id,
            campaign_id
        )

        return {"entries": entries}, 200

    except ValueError as error:
        return {"error": str(error)}, 400
@app.route("/entries/<int:entry_id>", methods=["PATCH"])

def update_entry(entry_id):

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return {"error": "A valid JSON body is required."}, 400

    try:
        user_id, guild_id, campaign_id = validate_scope(data)

        title = data.get("title")
        content = data.get("content")

        if title is not None and not isinstance(title, str):
            raise ValueError("Title must be a string.")

        if content is not None and not isinstance(content, str):
            raise ValueError("Content must be a string.")

        updated = database.update_entry(
            entry_id,
            user_id,
            guild_id,
            campaign_id,
            title=title,
            content=content
        )

        if not updated:
            return {"error": "Journal entry not found."}, 404

        return {
            "message": "Journal entry updated successfully.",
            "entry_id": entry_id
        }, 200

    except (ValueError, sqlite3.IntegrityError) as error:
        return {"error": str(error)}, 400
@app.route("/entries/<int:entry_id>", methods=["DELETE"])

def delete_entry(entry_id):

    try:
        user_id, guild_id, campaign_id = validate_scope(
            request.args
        )

        deleted = database.delete_entry(
            entry_id,
            user_id,
            guild_id,
            campaign_id
        )

        if not deleted:
            return {"error": "Journal entry not found."}, 404

        return {
            "message": "Journal entry deleted successfully.",
            "entry_id": entry_id
        }, 200

    except (ValueError, sqlite3.IntegrityError) as error:
        return {"error": str(error)}, 400
@app.route("/entries/search", methods=["GET"])

def search_entries():

    try:
        user_id, guild_id, campaign_id = validate_scope(
            request.args
        )

        keyword = request.args.get("keyword")

        if not isinstance(keyword, str):
            raise ValueError("A search keyword is required.")

        entries = database.search_entries(
            user_id,
            guild_id,
            campaign_id,
            keyword
        )

        return {"entries": entries}, 200

    except ValueError as error:
        return {"error": str(error)}, 400
                
if __name__ == "__main__":
    database.initialize_database()
    app.run(
        host="127.0.0.1",
        port=5003,
        debug=False
    )