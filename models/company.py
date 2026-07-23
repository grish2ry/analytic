class company:
    def __init__(self, inn, name):
        self.inn = str(inn).split(".")[0]
        self.name = name
        self.income = None
        self.percent = None
        self.location = None
        self.adress = None

    def set_percent(self, percent):
        self.percent = percent

    def set_EBIT_without_armotisation(self, EBIT_without_armotisation):
        self.EBIT_without_armotisation = EBIT_without_armotisation

    def set_location(self, location):
        self.location = location

    def set_income(self, income):
        self.income = income
