from pathlib import Path

from geopy.exc import GeocoderServiceError, GeocoderTimedOut, GeocoderUnavailable
from geopy.extra.rate_limiter import RateLimiter
from geopy.geocoders import Nominatim
from requests_cache import CachedSession

RUSSIA = "Россия"
class api_config:
    def __init__(
        self,
        agent="Mozilla/5.0",
        timeout=20,
        base_url="https://bo.nalog.gov.ru",
        cache_path=None,
        income_code="current2110",
        loss_code="current2120",
        net_profit_code = "current2400",
        tax_code = "current2410"
    ):
        self.income_code = income_code
        self.loss_code = loss_code
        self.agent = agent
        self.base_url = base_url
        self.timeout = timeout
        self.net_profit_code = net_profit_code
        self.tax_code = tax_code


        if cache_path is None:
            self.cache_path = Path.home() / ".analytics_cache" / "api_cache"
        else:
            self.cache_path = Path(cache_path)

        self.cache_path.parent.mkdir(exist_ok=True)
        self.session = CachedSession(
            str(self.cache_path),
            backend="sqlite",
            expire_after=None,
            allowable_methods=("GET",),
            stale_if_error=True,
        )
        self.session.trust_env = False
        self.location_cache = {}


class company_api:
    def __init__(self, config=None):
        self.config = config or api_config()
        self.geolocator = Nominatim(user_agent="analytics", timeout=10, proxies={})
        self.geocode = RateLimiter(
            self.geolocator.geocode,
            min_delay_seconds=1,
            max_retries=2,
            error_wait_seconds=5,
            swallow_exceptions=True,
        )

    def get_id(self, inn):
        response = self.config.session.get(
            f"{self.config.base_url}/advanced-search/organizations/search",
            params={"query": str(inn), "page": 0},
            headers={"User-Agent": self.config.agent},
            timeout=self.config.timeout,
        )
        if response.status_code != 200:
            print(f"Search error for INN {inn}: HTTP {response.status_code}")
            return None

        data = response.json()
        content = data.get("content", [])
        if not content:
            print(f"INN not found: {inn}")
            return None

        return content[0].get("id")

    def get_data(self, company_id):
        if company_id is None:
            return None

        response = self.config.session.get(
            f"{self.config.base_url}/nbo/organizations/{company_id}/bfo/",
            headers={
                "User-Agent": self.config.agent,
                "Accept": "application/json, text/plain, */*",
            },
            timeout=self.config.timeout,
        )
        if response.status_code != 200:
            print(f"BFO error for id={company_id}: HTTP {response.status_code}")
            return None

        data = response.json()
        if not data:
            print(f"No BFO for id={company_id}")
            return None

        report2025 = self._find_report_by_period(data, "2025")
        report2024 = self._find_report_by_period(data, "2024")
        if report2025 is None or report2024 is None:
            periods = [report.get("period") for report in data]
            print(f"No report 2025 or 2024 for id={company_id}. Periods: {periods}")
            return None

        income2025 = self._get_data_from_report(report2025, company_id, self.config.income_code)
        income2024 = self._get_data_from_report(report2024, company_id, self.config.income_code)
        
        if income2025 is None or income2024 is None:
            return None

        return income2025 * 1000, income2024 * 1000

    def get_EBITA(self, company_id):
        if company_id is None:
            return None

        response = self.config.session.get(
            f"{self.config.base_url}/nbo/organizations/{company_id}/bfo/",
            headers={
                "User-Agent": self.config.agent,
                "Accept": "application/json, text/plain, */*",
            },
            timeout=self.config.timeout,
        )
        if response.status_code != 200:
            print(f"BFO error for id={company_id}: HTTP {response.status_code}")
            return None

        data = response.json()
        if not data:
            print(f"No BFO for id={company_id}")
            return None

        report2025 = self._find_report_by_period(data, "2025")
        if report2025 is None:
            periods = [report.get("period") for report in data]
            print(f"No report 2025 for id={company_id}. Periods: {periods}")
            return None

        net_profit2025 = self._get_data_from_report(report2025, company_id, self.config.net_profit_code)
        tax2025 = self._get_data_from_report(report2025, company_id, self.config.tax_code)
        
        if net_profit2025 is None or tax2025 is None:
            return None

        return net_profit2025 * 1000, tax2025 * 1000
    def _find_report_by_period(self, reports, period):
        for report in reports:
            if str(report.get("period")) == period:
                return report
        return None

    def _get_data_from_report(self, report, company_id, code):
        type_corrections = report.get("typeCorrections", [])
        if not type_corrections:
            print(f"No typeCorrections for id={company_id}, period={report.get('period')}")
            return None

        correction = type_corrections[0].get("correction", {})
        financial_result = correction.get("financialResult", {})
        res = financial_result.get(code)
        if res is None:
            print(f"No res for id={company_id}, period={report.get('period')}")
            return None

        return res
    

    def get_location(self, inn):
        inn = str(inn)
        if inn in self.config.location_cache:
            return self.config.location_cache[inn]

        response = self.config.session.get(
            f"{self.config.base_url}/advanced-search/organizations/search",
            params={"query": inn, "page": 0},
            headers={"User-Agent": self.config.agent},
            timeout=self.config.timeout,
        )
        if response.status_code != 200:
            print(f"Location search error for INN {inn}: HTTP {response.status_code}")
            self.config.location_cache[inn] = None
            return None

        data = response.json()
        content = data.get("content", [])
        if not content:
            print(f"No location content for INN {inn}")
            self.config.location_cache[inn] = None
            return None

        company = content[0]
        office = company.get("office")
        if office:
            office = str(office).split(";")[0]

        address_parts = [
            RUSSIA,
            company.get("region"),
            company.get("city"),
            company.get("street"),
            company.get("house"),
            company.get("building"),
            office,
        ]
        full_address = ", ".join(str(part) for part in address_parts if part)

        try:
            location = self.geocode(full_address, timeout=10)
            self.config.location_cache[inn] = location
            return location
        except Exception as error:
            print(f"Geocode error for INN {inn}: {error}")
            self.config.location_cache[inn] = None
            return None
