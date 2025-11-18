from rest_framework import serializers

from .models import User
from .validators import validate_username


class UserSerializer(serializers.ModelSerializer):
    username = serializers.CharField(validators=[validate_username])

    class Meta:
        model = User
        fields = (
            'id', 'username', 'email', 'first_name', 'last_name', 'bio', 'role'
        )
        read_only_fields = ('id',)
