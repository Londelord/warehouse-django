from django.urls import path
from . import views

app_name = 'warehouse'

urlpatterns = [
    path('', views.index, name='index'),
    path('propose/', views.propose, name='propose'),
    path('receive/', views.receive_batch, name='receive'),
    path('issue/', views.issue, name='issue'),
    path('journal/', views.journal, name='journal'),
    path('search/', views.search, name='search'),
]
