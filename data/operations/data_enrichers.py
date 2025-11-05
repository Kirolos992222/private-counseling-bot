import json
import pandas as pd
from helper_functions import (
    save_json_file,
    read_json_file,
    simple_fuzzy_match,
    remove_emojis,
    classify_program,
)


def add_specializations_and_prices(data):
    """
    Add specializations list and price range to each program.
    Moved from full_data_pipeline.py DataProcessor.add_specializations_and_prices()
    """
    for entry in data:

        # Extract all specializations
        specializations = []
        prices = []

        # Access year data from year_details structure
        year_details = entry.get("year_details", {})

        for year_key in ["year_1", "year_2", "year_3", "year_4", "year_5"]:
            if year_key in year_details:
                for year_data in year_details[year_key]:

                    if isinstance(year_data, dict) and "specialization" in year_data:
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

        if prices:
            entry["price_average"] = sum(prices) / len(prices)

    save_json_file("data/programs/programs.json", data)
    print("✅ Added specializations and prices, saved to programs/programs.json")
    return data

def add_campuses(data):
    """
    Add campuses list to each program containing all unique campuses across all years.
    """
    for entry in data:
        # Set to store unique campuses
        all_campuses = set()
        
        # Access year data from year_details structure
        year_details = entry.get("year_details", {})
        
        for year_key in ["year_1", "year_2", "year_3", "year_4", "year_5"]:
            if year_key in year_details:
                for year_data in year_details[year_key]:
                    if isinstance(year_data, dict) and "campus" in year_data:
                        campus_list = year_data["campus"]
                        if isinstance(campus_list, list):
                            # Add all campuses from this year_data to the set
                            for campus in campus_list:
                                if campus and campus.strip():  # Only add non-empty campuses
                                    all_campuses.add(campus.strip())
        
        # Convert set to sorted list and add to entry
        entry["campuses"] = sorted(list(all_campuses)) if all_campuses else []

    save_json_file("data/programs/programs.json", data)
    print("✅ Added campuses, saved to programs/programs.json")
    return data

def add_accreditations(data):
    """
    Add accreditation information to each program.
    """
    for entry in data:
        # Set to store unique campuses
        all_accreditations = set()
        
        # Access year data from year_details structure
        year_details = entry.get("year_details", {})
        print(year_details)
        for year_key in ["year_1", "year_2", "year_3", "year_4", "year_5"]:
            if year_key in year_details:
                for year_data in year_details[year_key]:
                    if isinstance(year_data, dict) and "accreditations" in year_data:
                        accreditation_list = year_data["accreditations"]
                        if isinstance(accreditation_list, list):
                            # Add all accreditations from this year_data to the set
                            for accreditation in accreditation_list:
                                if accreditation and accreditation.strip():  # Only add non-empty accreditations
                                    all_accreditations.add(accreditation.strip())

        # Convert set to sorted list and add to entry
        entry["accreditations"] = sorted(list(all_accreditations)) if all_accreditations else []

    save_json_file("data/programs/programs.json", data)
    print("✅ Added accreditations, saved to programs/programs.json")
    return data


def add_language(data):
    """
    Add languages list to each program containing all unique languages across all years.
    Moved from full_data_pipeline.py DataProcessor.add_language()
    """
    for entry in data:
        # Set to store unique languages
        all_languages = set()

        # Access year data from year_details structure
        year_details = entry.get("year_details", {})

        for year_key in ["year_1", "year_2", "year_3", "year_4", "year_5"]:
            if year_key in year_details:
                for year_data in year_details[year_key]:
                    if isinstance(year_data, dict) and "intake_language" in year_data:
                        language = year_data["intake_language"]
                        if language and language.strip():
                            all_languages.add(language.strip())

        # Convert set to sorted list and add to entry
        entry["languages"] = sorted(list(all_languages)) if all_languages else []

    save_json_file("data/programs/programs.json", data)
    print("✅ Added languages, saved to programs/programs.json")
    return data


def school_field_type_matcher(data):
    """
    Match schools with their type and field from CSV.
    Moved from full_data_pipeline.py DataProcessor.school_field_type_matcher()
    """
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
    print("✅ Matched schools, saved to data/mappings/school_type_and_field.json")


def school_type_field_adder(data):
    """
    Add school type and field to each program from matched schools.
    Moved from full_data_pipeline.py DataProcessor.school_type_field_adder()
    """
    data_with_school_type = read_json_file("data/mappings/school_type_and_field.json")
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
    print("✅ Added school types and fields, saved to programs/programs.json")
    return data


def program_mapper(data):
    """
    Classify programs and add program_type field with business rules.
    Moved from full_data_pipeline.py DataProcessor.program_mapper()
    """
    programs_list = []
    for entity in data:
        programs_list.append(entity["program"].strip().lower())

    save_json_file("data/mappings/programs.json", list(programs_list))

    classified_programs = {
        program: classify_program(program) for program in programs_list
    }
    save_json_file("data/mappings/programs_classification.json", classified_programs)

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

    i = 1
    for entity in data:
        entity["program_id"] += i
        i += 1

    with open("data/raw/program_links_from_google_merged_WITH_MISSING (1).json", "r") as f:
        programs_link = json.load(f)

    programs_lst = []
    for i in programs_link:
        programs = i['programs']
        for program in programs:
            programs_lst.append(program)
    
    programs_dict = {program['program_name'].strip(): program['found_link'] for program in programs_lst}
    for program in data:
        program_name = program['program'].strip() 
        if program_name in programs_dict:
           program['program_link'] = programs_dict[program_name]

    save_json_file("data/programs/programs.json", data)
    print("✅ Classified programs, saved to programs/programs.json")
    return data
