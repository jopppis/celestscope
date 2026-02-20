"""Tests for StorageService."""

from unittest.mock import Mock, patch

import pytest

from celestscope_backend.services.storage_service import (
    StorageService,
    StorageServiceError,
)


@pytest.fixture
def mock_s3_client():
    return Mock()


@pytest.fixture
def storage_service(mock_s3_client):
    return StorageService(s3_client=mock_s3_client, storage_bucket="test-bucket")


def test_init_with_defaults():
    with patch(
        "celestscope_backend.services.storage_service.settings"
    ) as mock_settings:
        mock_settings.STORAGE_S3_BUCKET = "default-bucket"
        storage = StorageService()
        assert storage.storage_bucket == "default-bucket"
        assert storage._s3_client is None


def test_s3_client_property(storage_service, mock_s3_client):
    assert storage_service.s3_client == mock_s3_client


def test_s3_client_property_lazy_init():
    with (
        patch("celestscope_backend.services.storage_service.boto3") as mock_boto3,
        patch("celestscope_backend.services.storage_service.settings") as mock_settings,
    ):
        mock_settings.STORAGE_S3_ACCESS_KEY = "key"
        mock_settings.STORAGE_S3_SECRET_KEY = "secret"
        mock_settings.STORAGE_S3_ENDPOINT = "endpoint"

        storage = StorageService()
        client = storage.s3_client

        mock_boto3.client.assert_called_once_with(
            "s3",
            endpoint_url="endpoint",
            aws_access_key_id="key",
            aws_secret_access_key="secret",
        )
        assert client == mock_boto3.client.return_value


def test_generate_signed_url(storage_service, mock_s3_client):
    mock_s3_client.generate_presigned_url.return_value = "https://signed-url"
    url = storage_service.generate_signed_url("s3://test-bucket/test-key")

    assert url == "https://signed-url"
    mock_s3_client.generate_presigned_url.assert_called_once_with(
        "get_object",
        Params={"Bucket": "test-bucket", "Key": "test-key"},
        ExpiresIn=604800,
    )


def test_generate_signed_url_invalid_format(storage_service):
    with pytest.raises(StorageServiceError, match="Unsupported URL format"):
        storage_service.generate_signed_url("http://invalid-url")


def test_generate_signed_url_s3_error(storage_service, mock_s3_client):
    mock_s3_client.generate_presigned_url.side_effect = Exception("S3 error")
    with pytest.raises(StorageServiceError, match="Failed to generate signed URL"):
        storage_service.generate_signed_url("s3://test-bucket/test-key")


def test_try_generate_signed_url_returns_none_on_error(storage_service):
    url = storage_service.try_generate_signed_url("http://invalid-url")
    assert url is None


def test_try_generate_signed_scene_url_returns_none_on_error(storage_service):
    scene = Mock(url="http://invalid-url")
    url = storage_service.try_generate_signed_scene_url(scene)
    assert url is None


def test_try_generate_signed_scene_thumbnail_url_returns_none_on_error(
    storage_service,
):
    scene = Mock(thumbnail_url="http://invalid-url")
    url = storage_service.try_generate_signed_scene_thumbnail_url(scene)
    assert url is None


def test_upload_file(storage_service, mock_s3_client):
    from io import BytesIO

    file_buffer = BytesIO(b"test data")

    url = storage_service.upload_file(file_buffer, "test-key", "text/plain")

    assert url == "s3://test-bucket/test-key"
    mock_s3_client.put_object.assert_called_once_with(
        Bucket="test-bucket",
        Key="test-key",
        Body=b"test data",
        ContentType="text/plain",
    )


def test_download_file(storage_service, mock_s3_client):
    mock_response = {"Body": Mock(), "ContentType": "text/plain"}
    mock_response["Body"].read.return_value = b"test data"
    mock_s3_client.get_object.return_value = mock_response

    data, content_type = storage_service.download_file("s3://test-bucket/test-key")

    assert data == b"test data"
    assert content_type == "text/plain"
    mock_s3_client.get_object.assert_called_once_with(
        Bucket="test-bucket",
        Key="test-key",
    )


def test_get_storage_metrics(storage_service, mock_s3_client):
    paginator = Mock()
    mock_s3_client.get_paginator.return_value = paginator
    paginator.paginate.return_value = [
        {"Contents": [{"Size": 100}, {"Size": 200}]},
        {"Contents": [{"Size": 300}]},
    ]

    size, count = storage_service.get_storage_metrics()

    assert size == 600
    assert count == 3
    mock_s3_client.get_paginator.assert_called_once_with("list_objects_v2")
    paginator.paginate.assert_called_once_with(Bucket="test-bucket")
