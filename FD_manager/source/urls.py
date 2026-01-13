from  .views import MaturingFDsInternalView
from django.urls import path
urlpatterns = [
    # path('', views.home, name=''),
    path('internal/maturing-fds/', MaturingFDsInternalView.as_view(), name='internal-maturing-fds'),
]