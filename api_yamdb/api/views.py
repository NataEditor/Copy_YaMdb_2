from http import HTTPStatus

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Avg
from django_filters.rest_framework import DjangoFilterBackend

from rest_framework import viewsets, permissions, filters
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import AccessToken

from reviews.models import Category, Genre, Title, Review
from .filters import TitleFilter
from .mixins import ListCreateDestroyViewSet
from .permissions import (IsAnonymousReadOnly,
                          IsAuthenticatedAndOwner,
                          IsAdminOrModerator)
from .serializers import (UsersSerializer, CreateUserSerializer,
                          UserJWTTokenCreateSerializer,
                          CategorySerializer, GenreSerializer,
                          ReviewSerializer, CommentSerializer,
                          TitlesEditorSerializer, TitlesReadSerializer)

User = get_user_model()


class UsersViewSet(viewsets.ModelViewSet):
    """
    Вьюсет для работы с пользователями.
    """
    queryset = User.objects.all()
    permission_classes = [IsAdminOrModerator]
    serializer_class = UsersSerializer
    lookup_field = 'username'
    lookup_value_regex = '[^/]+'
    pagination_class = LimitOffsetPagination

    @action(methods=['patch', 'get'], detail=False,
            permission_classes=[permissions.IsAuthenticated],
            url_path='me', url_name='me')
    def me(self, request, *args, **kwargs):
        """
        Получение информации о текущем пользователе.
        Возможность частичного обновления профиля.
        """
        instance = self.request.user
        serializer = self.get_serializer(instance)
        if self.request.method == 'PATCH':
            serializer = self.get_serializer(
                instance, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save(role=self.request.user.role)
        return Response(serializer.data)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def user_create_view(request):
    """
    Создание нового пользователя и отправка подтверждения на email.
    """
    serializer = CreateUserSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    email = serializer.validated_data.get('email')
    username = serializer.validated_data.get('username')
    new_user = serializer.save()
    confirmation_code = default_token_generator.make_token(new_user)
    MESSAGE = (f'Здравствуйте, {username}! '
               f'Ваш код подтверждения: {confirmation_code}')
    send_mail(message=MESSAGE,
              subject='Confirmation code',
              recipient_list=[email],
              from_email=settings.DEFAULT_FROM_EMAIL)
    return Response(serializer.data, status=HTTPStatus.OK)


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def user_jwt_token_create_view(request):
    """
    Получение JWT-токена по данным пользователя и коду подтверждения.
    """
    serializer = UserJWTTokenCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    confirmation_code = serializer.validated_data.get('confirmation_code')
    username = serializer.validated_data.get('username')
    user = get_object_or_404(User, username=username)
    try:
        user.refresh_from_db()
        if default_token_generator.check_token(user, confirmation_code):
            token = AccessToken.for_user(user)
            return Response(
                data={'token': str(token)},
                status=HTTPStatus.OK
            )
    except Exception as e:
        print(f"Ошибка при проверке токена: {e}")
    return Response(
        'Неверный код подтверждения или имя пользователя!',
        status=HTTPStatus.BAD_REQUEST
    )


class CategoryViewSet(ListCreateDestroyViewSet):
    """
    Вьюсет для работы с категориями произведений.
    """
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = (IsAdminOrModerator,)
    filter_backends = (filters.SearchFilter,)
    search_fields = ("name",)
    lookup_field = "slug"


class GenreViewSet(ListCreateDestroyViewSet):
    """
    Вьюсет для работы с жанрами произведений.
    """
    queryset = Genre.objects.all()
    serializer_class = GenreSerializer
    permission_classes = (IsAdminOrModerator,)
    filter_backends = (filters.SearchFilter,)
    search_fields = ("name",)
    lookup_field = "slug"


class TitleViewSet(viewsets.ModelViewSet):
    """
    Вьюсет для работы с произведениями.
    """
    queryset = Title.objects.annotate(rating=Avg('reviews__score'))
    permission_classes = (IsAdminOrModerator,)
    filter_backends = (DjangoFilterBackend,)
    filterset_class = TitleFilter

    def get_serializer_class(self):
        """
        Возвращает подходящий сериализатор в зависимости от метода запроса.
        """
        if self.request.method in ['POST', 'PATCH']:
            return TitlesEditorSerializer
        return TitlesReadSerializer


class ReviewViewSet(viewsets.ModelViewSet):
    """
    Вьюсет для работы с отзывами.
    """
    serializer_class = ReviewSerializer
    permission_classes = (IsAuthenticatedAndOwner | IsAdminOrModerator,)

    def get_queryset(self):
        """
        Возвращает все отзывы, относящиеся к указанному произведению.
        """
        title = get_object_or_404(Title, pk=self.kwargs.get('title_id'))
        return title.reviews.all()

    def perform_create(self, serializer):
        """
        Сохраняет созданный отзыв.
        Привязывая его к текущему пользователю и произведению.
        """
        title = get_object_or_404(Title, pk=self.kwargs.get('title_id'))
        serializer.save(author=self.request.user, title=title)


class CommentViewSet(viewsets.ModelViewSet):
    """
    Вьюсет для работы с комментариями.
    """
    serializer_class = CommentSerializer
    permission_classes = (IsAuthenticatedAndOwner | IsAdminOrModerator,)

    def get_queryset(self):
        """
        Возвращает все комментарии, относящиеся к указанному отзыву.
        """
        review = get_object_or_404(
            Review, pk=self.kwargs.get("review_id"),
            title__pk=self.kwargs.get('title_id')
        )
        return review.comments.all()

    def perform_create(self, serializer):
        """
        Сохраняет созданный комментарий.
        Привязывая его к текущему пользователю и отзыву.
        """
        title_id = self.kwargs.get('title_id')
        review_id = self.kwargs.get('review_id')
        review = get_object_or_404(Review, id=review_id, title=title_id)
        serializer.save(author=self.request.user, review=review)
