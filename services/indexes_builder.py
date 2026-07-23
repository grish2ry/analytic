import models.company as co
import services.http_service as http

INN_COLUMN = "ИНН"
NAME_COLUMN = "Наименование / ФИО"

class index_builder:
    def __init__(self):
        self.service = http.company_api()
        self.count_by_percent = {}
        self.skipped_income = 0
        self.skipped_EBITA = 0
        self.companies = []

    def fill_inns(self, df):
        for i in range(len(df)):
            inn = df.iloc[i][INN_COLUMN]
            name = df.iloc[i][NAME_COLUMN]
            if inn == inn:
                self.companies.append(co.company(inn, name))

    def build_index_by_income(self):
        total = len(self.companies)
        for index, comp in enumerate(self.companies, start=1):
            company_id = self.service.get_id(comp.inn)
            data = self.service.get_data(company_id)

            if data is None:
                self.skipped_income += 1
            else:
                comp.set_income(data)

            EBITA = self.service.get_EBITA(company_id)
            if EBITA is None:
                self.skipped_EBITA += 1
            else:
                comp.set_EBIT_without_armotisation(sum(EBITA))  

            if index % 100 == 0 or index == total:
                print(
                    f"Processed INN: {index}/{total}, "
                    f"success: {self._count_companies_with_income()}, "
                    f"skipped: {self.skipped_income}"
                )
                print(f"Processed EBITA : {index}/{total}, "
                    f"success: {index - self.skipped_EBITA}, "
                    f"skipped: {self.skipped_EBITA}")




    def build_index_by_percent(self):
        companies_with_income = [comp for comp in self.companies if comp.income is not None]
        total = len(companies_with_income)

        for index, comp in enumerate(companies_with_income, start=1):
            income2025, income2024 = comp.income
            if not income2024 or not income2025:
                self.skipped_income += 1
                continue

            percent = round(((income2025 - income2024) / income2024) * 100)
            comp.set_percent(percent)
            if percent not in self.count_by_percent:
                self.count_by_percent[percent] = 1
            else:
                self.count_by_percent[percent] += 1

            if index % 100 == 0 or index == total:
                print(
                    f"Built percents: {index}/{total}, "
                    f"unique values: {len(self.count_by_percent)}"
                )

    def get_top_500(self):
        companies_with_income = [comp for comp in self.companies if comp.income is not None]
        top_companies = sorted(
            companies_with_income,
            key=lambda comp: comp.income[0],
            reverse=True,
        )[:50]

        for index, comp in enumerate(top_companies, start=1):
            location = self.service.get_location(comp.inn)
            if location:
                comp.set_location(location)
                print(
                    f"{index}/{len(top_companies)} id = {comp.inn}, "
                    f"location = ({location.latitude}, {location.longitude})"
                )
            else:
                print(f"{index}/{len(top_companies)} id = {comp.inn}, location = None")

        return top_companies

    def _count_companies_with_income(self):
        return sum(1 for comp in self.companies if comp.income is not None)
