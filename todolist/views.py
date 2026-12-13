from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from .models import Todo
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

# Create your views here.
def index(request):
    todos = Todo.objects.all()
    return render(request, "base.html", {"todo_list": todos})

@require_http_methods(["POST"])
def add(request):
    title = request.POST["title"]
    todo = Todo(title=title)
    todo.save()
    return redirect("index")

def update(request, todo_id):
    todo = Todo.objects.get(id=todo_id)
    todo.complete = not todo.complete
    todo.save()
    return redirect("index")

def delete(request, todo_id):
    todo = Todo.objects.get(id=todo_id)
    todo.delete()
    return redirect("index")

def api_tasks(request):
    todos = Todo.objects.all()

    data = [
        {
            "id": todo.id,
            "title": todo.title,
            "complete": todo.complete
        }
        for todo in todos
    ]
    return JsonResponse(data, safe=False)

@csrf_exempt
@require_http_methods(["POST"])
def api_add_task(request):
    try:
        data = json.loads(request.body)
        title = data.get("title", "").strip()

        if not title:
            return JsonResponse({"error": "Task title is required"}, status=400)

        todo = Todo.objects.create(title=title)

        return JsonResponse({
            "id": todo.id,
            "title": todo.title,
            "complete": todo.complete
        }, status=201)

    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    return JsonResponse(data, safe=False)