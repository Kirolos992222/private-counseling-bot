import json
import jwt
import requests
import pandas as pd
from sqlalchemy import table
import tables
from helper_functions import *
from datetime import datetime, timedelta, timezone


class DataProcessor:

    def __init__(self, json_file_path):
        self.json_file_path = json_file_path
        self.tables = self._load_tables()
        self.mappings = self._create_mappings()
        self.data = self._create_data()
        self.SECRET = "-_v7QkojB2-N-2u-w4OeXjBJLASKD1Sc6wQR8EHp0_9JIV6MmN6UJft20G9XUx4XuZz5eLda7xqbzja-CW09dA"
        self.BASE_URL = "http://34.171.20.219:8000/instance2"
        self.filtered_data = self._fetch_and_save_filtered_data()

    def generate_token(self):
        payload = {
            "service": "ai-agent",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=120),
        }
        return jwt.encode(payload, self.SECRET, algorithm="HS256")

    def call_endpoint(self, endpoint: str):
        token = self.generate_token()
        headers = {"Authorization": f"Bearer {token}"}
        url = f"{self.BASE_URL}{endpoint}"

        response = requests.get(url, headers=headers)

        if response.status_code == 200:
            print(f"✅ Data from {endpoint}:")
            return response.json()
        else:
            print(f"❌ Failed {response.status_code}: {response.text}")
            return None

    def _fetch_and_save_filtered_data(self, output_path="data/raw/new_tables.json"):
        """
        Fetch data from API endpoints, filter out test data, and save to JSON file.
        """

        print("Fetching data from API endpoints...")
        schools = self.call_endpoint("/agent/all-schools")
        programs = self.call_endpoint("/agent/all-programs")
        years = self.call_endpoint("/agent/all-years")
        intake = self.call_endpoint("/agent/all-program-intakes")
        spe = self.call_endpoint("/agent/all-program-specializations")

        filtered_schools = [
            school
            for school in schools["data"]
            if school["school_name"] != "test school"
        ]
        filtered_programs = [
            program
            for program in programs["data"]
            if program["program_name"].lower() != "test"
        ]

        data_lst = [
            filtered_schools,
            filtered_programs,
            years["data"],
            intake["data"],
            spe["data"],
        ]

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data_lst, f, indent=4, ensure_ascii=False)

        print(f"✅ Data saved to {output_path}")

    def _load_tables(self):
        raw_data = read_json_file(self.json_file_path)
        print(f"Loaded raw data from {self.json_file_path}")

        tables = dict()
        tables["schools"] = raw_data[0]
        tables["programs"] = raw_data[1]
        tables["program_year"] = raw_data[2]
        tables["program_intakes"] = raw_data[3]
        tables["program_specializations"] = raw_data[4]

        return tables

    def _create_mappings(self):
        tables = self.tables
        year_id_mapping = {}
        program_year_mapping = {}
        program_intakes_mapping = {}
        program_school_mapping = {}
        school_name_mapping = {}
        program_name_mapping = {}
        program_description_mapping = {}

        for entity in tables["program_year"]:
            year_id_mapping[entity["year_id"]] = entity["program_year"]
            program_year_mapping[entity["program_id"]] = entity["program_year"]

        for program in tables["program_intakes"]:
            if program["program_id"] in program_intakes_mapping:
                program_intakes_mapping[program["program_id"]].append(
                    program["program_intake"]
                )
            else:
                program_intakes_mapping[program["program_id"]] = [
                    program["program_intake"]
                ]

        # mappings for each program_id with it's schools_id
        for program in tables["programs"]:
            program_school_mapping[program["program_id"]] = program["school_id"]
            program_name_mapping[program["program_id"]] = program["program_name"]
            program_description_mapping[program["program_id"]] = program["overview_en"]

        # mapping for school_id with it's name, description and rank
        for school in tables["schools"]:
            school_name_mapping[school["school_id"]] = [
                school["school_name"],
                school["description_en"],
                school["rank"],
            ]

        # add all mappings to mappings dict and return it
        mappings = {
            "year_id": year_id_mapping,
            "program_year": program_year_mapping,
            "program_intakes": program_intakes_mapping,
            "program_school": program_school_mapping,
            "school_name": school_name_mapping,
            "program_name": program_name_mapping,
            "program_description": program_description_mapping,
        }

        return mappings

    def _create_data(self):
        mappings = self.mappings
        tables = self.tables

        dummy_data = []

        program_ids = {program["program_id"] for program in tables["programs"]}

        for program_id in program_ids:

            program_intakes_temp = []  # Storing all intakes for a program
            program_specializations_temp = (
                []
            )  # Storing all specializations for a program

            dummy_dict = (
                {}
            )  # The smallest unit of data that will be appended to the data list
            dummy_dict["program"] = mappings["program_name"][
                program_id
            ]  # Get the program name
            dummy_dict["program_description"] = mappings["program_description"][
                program_id
            ]  # Get the program description

            school_id = mappings["program_school"][program_id]
            dummy_dict["school"] = mappings["school_name"][school_id][
                0
            ]  # Get the school name
            dummy_dict["rank"] = mappings["school_name"][school_id][
                2
            ]  # Get the school rank

            for program_intake in tables["program_intakes"]:
                if program_intake["program_id"] == program_id:
                    program_intakes_temp.append(program_intake)

                    # Remove unwanted keys
                    keys_to_exclude = {"program_id", "intake_id", "year_id"}
                    filtered_intake = {
                        k: v
                        for k, v in program_intake.items()
                        if k not in keys_to_exclude
                    }

                    year_key = f"year_{mappings['year_id'][program_intake['year_id']]}"
                    if year_key in dummy_dict:
                        dummy_dict[f"{year_key}"].append(filtered_intake)
                    else:
                        dummy_dict[f"{year_key}"] = [filtered_intake]

            for program_specialization in tables["program_specializations"]:
                if program_specialization["program_id"] == program_id:
                    program_specializations_temp.append(program_specialization)

                    # Remove unwanted keys
                    keys_to_exclude = {
                        "program_id",
                        "specialization_id",
                        "year_id",
                        "live_in_eu",
                        "not_live_in_eu",
                        "price",
                    }
                    filtered_specialization = {
                        k: v
                        for k, v in program_specialization.items()
                        if k not in keys_to_exclude
                    }

                    year_key = (
                        f"year_{mappings['year_id'][program_specialization['year_id']]}"
                    )
                    if year_key in dummy_dict:
                        dummy_dict[f"{year_key}"].append(filtered_specialization)

            dummy_data.append(dummy_dict)
        save_json_file("data/programs/raw_data.json", dummy_data)
        return dummy_data

    def add_specializations_and_prices(self):
        data = self.data
        for entry in data:

            # Extract all specializations
            specializations = []
            prices = []

            for year_key in ["year_1", "year_2", "year_3", "year_4", "year_5"]:
                if year_key in entry:
                    for year_data in entry[year_key]:

                        if (
                            isinstance(year_data, dict)
                            and "specialization" in year_data
                        ):
                            spec = year_data["specialization"]
                            if spec and spec not in specializations:
                                specializations.append(spec.strip())

                        if isinstance(year_data, dict) and "price" in year_data:
                            try:
                                # Clean and convert price to float
                                price_str = str(year_data["price"]).strip()
                                if price_str and price_str.lower() not in [
                                    "nan",
                                    "none",
                                    "",
                                    "null",
                                ]:
                                    # Remove currency symbols and commas
                                    clean_price = (
                                        price_str.replace("€", "")
                                        .replace(",", "")
                                        .replace(" ", "")
                                    )
                                    price_value = float(clean_price)
                                    if price_value > 0:  # Only add positive prices
                                        prices.append(price_value)
                            except (ValueError, TypeError):
                                # Skip invalid price values
                                continue

            # Add specializations to top level
            entry["specializations"] = (
                specializations if specializations else "no specializations"
            )

            if prices:
                min_price = min(prices)
                max_price = max(prices)
                if min_price == max_price:
                    entry["price_range"] = f"€{int(min_price)}"
                else:
                    entry["price_range"] = f"€{int(min_price)}-€{int(max_price)}"
            else:
                entry["price_range"] = "Price not available"
        save_json_file("data/programs/programs.json", data)
        self.data = data  # Update the data attribute with the modified data
        return data

    def school_field_type_matcher(self):
        data = self.data
        programs = pd.read_csv("data/raw/programs.csv")

        # Replace all columns names spaces with underscores and lowercase them
        programs.columns = programs.columns.str.replace(" ", "_")
        programs.columns = programs.columns.str.lower()

        # Apply to specific columns
        programs["field"] = programs["field"].apply(remove_emojis)
        programs["grande_ecole_or_ecole_spécialisée"] = programs[
            "grande_ecole_or_ecole_spécialisée"
        ].apply(remove_emojis)

        csv_schools = programs["school_name"].unique().tolist()
        # make all school names lowercase and strip spaces
        csv_schools = [school.strip() for school in csv_schools]
        # make all school names lowercase and strip spaces in programs csv
        programs["school_name"] = programs["school_name"].str.strip()

        data_entry_schools = [item["school"].strip() for item in data]

        matched_schools = {}
        unmatched_schools = []
        for csv_school in csv_schools:
            # print(csv_school)
            match = False
            for data_entry_school in data_entry_schools:
                score = simple_fuzzy_match(csv_school, data_entry_school)
                if score == 1:  # If the match is good enough
                    match = True
                    filtered_programs = programs[programs["school_name"] == csv_school]
                    dummy = {
                        f"{data_entry_school}": {
                            "school_type": filtered_programs[
                                "grande_ecole_or_ecole_spécialisée"
                            ].values[0],
                            "field": filtered_programs["field"].values[0],
                        }
                    }
                    matched_schools.update(dummy)
                    break

            if not match:
                unmatched_schools.append(csv_school)
                print(f"no match found for csv school {csv_school}")

        save_json_file("data/mappings/school_type_and_field.json", matched_schools)
        save_json_file("data/mappings/unmatched_schools.json", unmatched_schools)

    def school_type_field_adder(self):
        data = self.data
        data_with_school_type = read_json_file(
            "data/mappings/school_type_and_field.json"
        )
        # add for each index of the list data the school type and field according to the school name
        for item in data:
            school_name = item["school"].strip()  # Get the school name and strip spaces
            if school_name in data_with_school_type:
                item["school_type"] = data_with_school_type[school_name][
                    "school_type"
                ].strip()
                item["field"] = data_with_school_type[school_name]["field"].strip()
                continue
            else:
                print(f"no match found for {school_name}")
                item["school_type"] = None
                item["field"] = None

        save_json_file("data/programs/programs.json", data)
        self.data = data  # Update the data attribute with the modified data

    def program_mapper(self):
        data = self.data

        programs_list = []
        for entity in data:
            programs_list.append(entity["program"].strip().lower())

        save_json_file("data/mappings/programs.json", list(programs_list))

        classified_programs = {
            program: classify_program(program) for program in programs_list
        }
        save_json_file(
            "data/mappings/programs_classification.json", classified_programs
        )

        # Add a program_type filed to the data and fill it from the classified_programs
        for entity in data:
            program_name = entity["program"].strip().lower()
            # Check if the program name exists in classified_programs
            if program_name in classified_programs:
                program_type = classified_programs[program_name]
                entity["program_type"] = program_type
            else:
                entity["program_type"] = ""

        # For each entity in data look for entity['program_type'] == 'MBA'
        # Then look for entity['school_type'] if school_type is ecole specialise then program_type = 'mastere'
        for entity in data:
            if entity["program_type"] == "MBA":
                if entity["school_type"] == "Ecole Spécialisée":
                    entity["program_type"] = "less selective master"

        # for any less selective master in grande ecole turn it into Master
        for entity in data:
            if entity["program_type"] == "less selective master":
                if entity["school_type"] == "Grande Ecole":
                    entity["program_type"] = "Master"

        for entity in data:
            if entity["program_type"] == "Master":
                if entity["school_type"] == "Ecole Spécialisée":
                    entity["program_type"] = "less selective master"

        save_json_file("data/programs/programs.json", data)

        # generator = DataSummaryGenerator(data = data)
        # summary = generator.generate_complete_summary()

    def transform_data(self):
        self.program_mapper()


if __name__ == "__main__":
    processor = DataProcessor("data/raw/new_tables.json")
    processor.add_specializations_and_prices()
    processor.school_field_type_matcher()
    processor.school_type_field_adder()
    processor.program_mapper()
    processor.transform_data()
