from django.shortcuts import render


def home(request):
    return render(request, "frontend/index.html")


def shared_collection_page(request, token):
    return render(request, "frontend/index.html", {"shared_token": str(token)})
