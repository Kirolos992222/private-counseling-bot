from helper_functions import load_json, save_json_file

tables = load_json("data/raw/new_tables.json")


def load_tables():
    raw_data = read_json_file(self.json_file_path)
    print(f"Loaded raw data from {self.json_file_path}")

    tables = dict()
    tables["schools"] = raw_data[0]
    tables["programs"] = raw_data[1]
    tables["program_year"] = raw_data[2]
    tables["program_intakes"] = raw_data[3]
    tables["program_specializations"] = raw_data[4]

    return tables


def create_mappings():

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
            program_intakes_mapping[program["program_id"]] = [program["program_intake"]]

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

    save_json_file("data/mappings.json", mappings)
    return mappings
