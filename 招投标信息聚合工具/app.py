"""
Bid Aggregator - Main Flask Application
Web UI for bidding information aggregation tool.
"""
import os
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_from_directory

from modules.orchestrator import Orchestrator
from config import OUTPUT_DIR

app = Flask(__name__)
orchestrator = Orchestrator()


@app.route("/")
def index():
    """Main page."""
    return render_template("index.html")


@app.route("/api/parse", methods=["POST"])
def api_parse():
    """Parse a natural language query."""
    data = request.get_json()
    query = data.get("query", "").strip()
    
    if not query:
        return jsonify({"success": False, "error": "请输入查询内容"}), 400
    
    intent = orchestrator.parse_query(query)
    return jsonify({
        "success": True,
        "parsed": intent.to_dict(),
    })


@app.route("/api/search", methods=["POST"])
def api_search():
    """Execute a search query - full pipeline."""
    data = request.get_json()
    query = data.get("query", "").strip()
    use_mock = data.get("use_mock", True)  # Default to mock for demo
    
    if not query:
        return jsonify({"success": False, "error": "请输入查询内容"}), 400
    
    try:
        result = orchestrator.process(query, use_mock=use_mock)
        return jsonify(result)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/tasks", methods=["GET"])
def api_tasks():
    """Get all tasks."""
    tasks = orchestrator.get_all_tasks()
    return jsonify({"success": True, "tasks": tasks})


@app.route("/api/tasks/<int:task_id>", methods=["GET"])
def api_task_detail(task_id):
    """Get task details."""
    task = orchestrator.get_task_status(task_id)
    if not task:
        return jsonify({"success": False, "error": "任务不存在"}), 404
    return jsonify({"success": True, "task": task})


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def api_delete_task(task_id):
    """Delete a task."""
    orchestrator.delete_task(task_id)
    return jsonify({"success": True})


@app.route("/api/scheduled", methods=["GET"])
def api_scheduled():
    """Get scheduled jobs info."""
    jobs = orchestrator.get_scheduled_jobs()
    return jsonify({"success": True, "jobs": jobs})


@app.route("/api/outputs", methods=["GET"])
def api_outputs():
    """List all generated output files."""
    files = []
    if os.path.exists(OUTPUT_DIR):
        for f in sorted(os.listdir(OUTPUT_DIR), reverse=True):
            if f.endswith(".docx"):
                fpath = os.path.join(OUTPUT_DIR, f)
                files.append({
                    "name": f,
                    "path": f"/output/{f}",
                    "size": os.path.getsize(fpath),
                    "created": datetime.fromtimestamp(os.path.getctime(fpath)).strftime("%Y-%m-%d %H:%M"),
                })
    return jsonify({"success": True, "files": files})


@app.route("/output/<path:filename>")
def download_output(filename):
    """Download a generated output file."""
    return send_from_directory(OUTPUT_DIR, filename, as_attachment=True)


if __name__ == "__main__":
    print("=" * 60)
    print("  招投标信息聚合工具 - Bid Aggregator")
    print("=" * 60)
    print(f"  Output directory: {OUTPUT_DIR}")
    print(f"  Starting server at http://127.0.0.1:5000")
    print("=" * 60)
    app.run(host="127.0.0.1", port=5000, debug=True)
