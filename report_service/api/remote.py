import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from rest_framework.exceptions import APIException, ValidationError


class Unavailable(APIException):
    status_code = 503
    default_detail = "Khong ket noi duoc dich vu lien quan"


def fetch(request, url):
    headers = {"Authorization": request.headers.get("Authorization", "")}
    try:
        with urlopen(Request(url, headers=headers), timeout=5) as res:
            return json.load(res)
    except HTTPError as error:
        if error.code == 404:
            raise ValidationError({"detail": f"Khong tim thay {url}"})
        raise Unavailable()
    except URLError:
        raise Unavailable()
