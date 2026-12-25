from django.shortcuts import render
from django.urls import path

from .queries import measure

SIZES = ("1", "30", "300")


def dashboard(request):
    size = request.GET.get("size")
    if size not in SIZES:
        size = "30"
    joined = request.GET.get("mode") == "join"
    baseline, lazy_sql = measure(int(size), join=False)
    optimized, join_sql = measure(int(size), join=True)
    sql = join_sql if joined else lazy_sql
    return render(request, "dashboard.html", {
        "sizes": SIZES,
        "size": size,
        "joined": joined,
        "rows": optimized if joined else baseline,
        "equal": baseline == optimized,
        "lazy": len(lazy_sql),
        "eager": len(join_sql),
        "saved": len(lazy_sql) - len(join_sql),
        "sql": sql,
    })


urlpatterns = [path("", dashboard)]
