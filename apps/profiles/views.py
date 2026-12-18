from django.shortcuts import render

# Create your views here.

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework import status

from .serializers import EditProfileSerializer


class EditProfileAPIView(APIView):

    permission_classes = [IsAuthenticated]

    parser_classes = [
        MultiPartParser,
        FormParser,
        JSONParser
    ]

    def get(self, request):

        serializer = EditProfileSerializer(
            request.user,
            context={"request": request}
        )

        return Response({
            "success": True,
            "message": "Profile fetched successfully.",
            "data": serializer.data
        }, status=status.HTTP_200_OK)

    def patch(self, request):

        serializer = EditProfileSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()

            return Response({
                "success": True,
                "message": "Profile updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        return Response({
            "success": False,
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):

        serializer = EditProfileSerializer(
            request.user,
            data=request.data,
            partial=False,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()

            return Response({
                "success": True,
                "message": "Profile updated successfully.",
                "data": serializer.data
            }, status=status.HTTP_200_OK)

        return Response({
            "success": False,
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)




from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import PageNumberPagination

from .models import UserProfile
from .serializers import AllUserProfileSerializer


class UserProfilePagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100


class AllUserProfilesAPIView(ListAPIView):

    serializer_class = AllUserProfileSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = UserProfilePagination

    def get_queryset(self):
        return (
            UserProfile.objects
            .filter(user__is_active=True)
            .select_related("user")
            .order_by("-created_at")
        )
