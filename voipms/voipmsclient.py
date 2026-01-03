import requests, json
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry

# Handle library reorganisation Python 2 > Python 3.
try:
    from urllib.parse import urlencode
except ImportError:
    from urllib import urlencode

from .helpers import ERROR_CODES


class VoipMsClient(object):
    """
    Voip.ms class to communicate with the v1 REST API
    """
    def __init__(self, voip_user, voip_api_password, retries=3, backoff_factor=0.3):
        """
        Initialize the class with you voip_user and voip_api_password.

        :param voip_user: voip.ms user id (email)
        :type voip_user: :py:class:`str`
        :param voip_api_password: voip.ms API Password
        :type voip_api_password: :py:class:`str`
        :param retries: Number of times to retry a request in case of failure
        :type retries: :py:class:`int`
        :param backoff_factor: A backoff factor to apply between retry attempts
        :type backoff_factor: :py:class:`float`
        """
        super(VoipMsClient, self).__init__()
        self.base_url = 'https://voip.ms/api/v1/rest.php?api_username={}&api_password={}&'.format(voip_user, voip_api_password)
        self.post_url = 'https://voip.ms/api/v1/rest.php'
        self.voip_user = voip_user
        self.voip_api_password = voip_api_password

        # Create a session object to apply the retry strategy
        self.session = requests.Session()
        # Configure the Retry strategy
        retry = Retry(
            total=retries,
            read=retries,
            connect=retries, # This handles connection errors, including DNS failures
            backoff_factor=backoff_factor,
            # Set allowed_methods to False to allow retries on methods like POST as well
            allowed_methods=False,
            status_forcelist=[500, 502, 503, 504], # Also retry on common server errors
        )
        # Mount the HTTPAdapter to the session for both http and https
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount('http://', adapter)
        self.session.mount('https://', adapter)

    def _error_code(self, status):
        """
        Verify if query responded with error

        :param status: status from the voip.ms API
        :type voip_user: :py:class:`str`
        :returns: True
        """
        if status in ERROR_CODES:
            raise TypeError(ERROR_CODES[status])
        return None

    def _get(self, method, parameters=None):
        """
        Handle authenticated GET requests

        :param method: The method call for the API
        :type method: :py:class:`str`
        :param parameters: The query string parameters
        :type parameters: :py:class:`str`
        :returns: The JSON output from the API
        """

        # The `method` param can be passed in as a tuple containing both
        # params - unpack in that case.
        if isinstance(method, tuple):
            method, parameters = method

        query_set = {
            "method": method
        }
        if parameters:
            query_set.update(parameters)
        url = self.base_url + urlencode(query_set, safe='@:').replace('%2F', '/').replace('%3A', ':').replace('%0D%0A', '+').replace('%0A', '+').replace('%21', '+')

        try:
            r = self.session.get(url)
        except requests.exceptions.RequestException as e:
            raise e
        else:
            r.raise_for_status()
            if r.status_code == 204:
                return None
            r_json = r.json()
            status = r_json["status"]
            if status != "success":
                self._error_code(status)
            return r_json

    def _post(self, method, parameters=None):
        """
        Handle authenticated POST requests

        :param method: The method call for the API
        :type method: :py:class:`str`
        :param parameters: The POST parameters
        :type parameters: :py:class:`str`
        :returns: The JSON output from the API
        """
        url = self.post_url
        headers = {
            'api_username' : self.voip_user,
            'api_password' : self.voip_api_password,
            "method" : method
        }
        parameters.update(headers)

        try:
            r = self.session.post(url, data=parameters)
        except requests.exceptions.RequestException as e:
            raise e
        else:
            r.raise_for_status()
            if r.status_code == 204:
                return None
            r_json = r.json()
            status = r_json["status"]
            if status != "success":
                self._error_code(status)
            return r_json
