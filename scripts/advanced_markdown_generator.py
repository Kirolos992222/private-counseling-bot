#!/usr/bin/env python3
"""
Advanced Markdown Generator with filtering and search capabilities.
"""

import json
import os
from typing import Dict, List, Any, Optional, Set
import argparse
from collections import defaultdict


class AdvancedMarkdownGenerator:
    """Advanced markdown generator with filtering and search capabilities."""

    def __init__(self, data_file: str, output_dir: str = "markdown_advanced"):
        self.data_file = data_file
        self.output_dir = output_dir
        self.programs = []

        os.makedirs(output_dir, exist_ok=True)

    def load_data(self):
        """Load program data from JSON file."""
        with open(self.data_file, "r", encoding="utf-8") as f:
            self.programs = json.load(f)
        print(f"Loaded {len(self.programs)} programs")

    def filter_programs(
        self,
        field: Optional[str] = None,
        program_type: Optional[str] = None,
        school_type: Optional[str] = None,
        max_price: Optional[int] = None,
        min_price: Optional[int] = None,
        language: Optional[str] = None,
        has_specializations: Optional[bool] = None,
        alternance_available: Optional[bool] = None,
    ) -> List[Dict]:
        """Filter programs based on criteria."""
        filtered = []

        for program in self.programs:
            # Field filter
            if field and program.get("field", "").lower() != field.lower():
                continue

            # Program type filter
            if (
                program_type
                and program.get("program_type", "").lower() != program_type.lower()
            ):
                continue

            # School type filter
            if (
                school_type
                and program.get("school_type", "").lower() != school_type.lower()
            ):
                continue

            # Price range filter
            price_range = program.get("price_range", "")
            if price_range and (max_price is not None or min_price is not None):
                # Extract price numbers from range like "€9950-€10950" or "€9950"
                import re

                prices = re.findall(r"€(\d+)", price_range)
                if prices:
                    program_prices = [int(p) for p in prices]
                    min_prog_price = min(program_prices)
                    max_prog_price = max(program_prices)

                    if min_price is not None and max_prog_price < min_price:
                        continue
                    if max_price is not None and min_prog_price > max_price:
                        continue

            # Language filter
            if language:
                has_language = False
                for year_key in ["year_1", "year_2", "year_3", "year_4", "year_5"]:
                    if year_key in program:
                        for entry in program[year_key]:
                            if (
                                entry.get("intake_language", "").lower()
                                == language.lower()
                            ):
                                has_language = True
                                break
                        if has_language:
                            break
                if not has_language:
                    continue

            # Specializations filter
            if has_specializations is not None:
                specializations = program.get("specializations", "")
                has_spec = specializations and specializations != "no specializations"
                if has_specializations != has_spec:
                    continue

            # Alternance filter
            if alternance_available is not None:
                has_alternance = False
                for year_key in ["year_1", "year_2", "year_3", "year_4", "year_5"]:
                    if year_key in program:
                        for entry in program[year_key]:
                            if entry.get("alternance") in [
                                "Available",
                                "Alternance_Only",
                            ]:
                                has_alternance = True
                                break
                        if has_alternance:
                            break
                if alternance_available != has_alternance:
                    continue

            filtered.append(program)

        return filtered

    def generate_filtered_guide(
        self,
        field: Optional[str] = None,
        program_type: Optional[str] = None,
        max_price: Optional[int] = None,
        language: Optional[str] = None,
    ) -> str:
        """Generate a specialized guide for filtered programs."""
        filtered = self.filter_programs(
            field=field,
            program_type=program_type,
            max_price=max_price,
            language=language,
        )

        # Create title based on filters
        title_parts = []
        if field:
            title_parts.append(f"{field}")
        if program_type:
            title_parts.append(f"{program_type}")
        if max_price:
            title_parts.append(f"Under €{max_price}")
        if language:
            title_parts.append(f"in {language}")

        title = " ".join(title_parts) if title_parts else "All Programs"

        markdown = f"# {title} Programs Guide\n\n"
        markdown += f"*Found {len(filtered)} programs matching your criteria*\n\n"

        if not filtered:
            markdown += "No programs found matching the specified criteria.\n"
            return markdown

        # Group by price ranges for better organization
        price_groups = defaultdict(list)
        for program in filtered:
            price_range = program.get("price_range", "Price not available")
            # Extract first price for sorting
            import re

            prices = re.findall(r"€(\d+)", price_range)
            if prices:
                min_price = int(prices[0])
                if min_price < 10000:
                    price_groups["Under €10,000"].append(program)
                elif min_price < 15000:
                    price_groups["€10,000 - €15,000"].append(program)
                elif min_price < 20000:
                    price_groups["€15,000 - €20,000"].append(program)
                else:
                    price_groups["Over €20,000"].append(program)
            else:
                price_groups["Price not specified"].append(program)

        # Generate content by price groups
        for price_group, programs in sorted(price_groups.items()):
            markdown += f"## {price_group} ({len(programs)} programs)\n\n"

            for program in sorted(programs, key=lambda x: x.get("program", "")):
                program_name = program.get("program", "Unknown Program")
                school = program.get("school", "Unknown School")
                price_range = program.get("price_range", "Price not available")
                specializations = program.get("specializations", "no specializations")
                school_type = program.get("school_type", "Unknown")

                markdown += f"### {program_name}\n"
                markdown += f"**School:** {school} ({school_type})\n\n"
                markdown += f"**Price:** {price_range}\n\n"

                if specializations and specializations != "no specializations":
                    if isinstance(specializations, list):
                        spec_text = ", ".join(specializations)
                    else:
                        spec_text = specializations
                    markdown += f"**Specializations:** {spec_text}\n\n"

                description = program.get(
                    "program_description", "No description available"
                )
                # Truncate description for overview
                if len(description) > 300:
                    description = description[:300] + "..."
                markdown += f"{description}\n\n"

                # Add practical info
                all_year_data = []
                for year_key in ["year_1", "year_2", "year_3", "year_4", "year_5"]:
                    if year_key in program:
                        all_year_data.extend(program[year_key])

                # Extract unique campuses and languages
                campuses = set()
                languages = set()
                alternance_options = set()

                for entry in all_year_data:
                    if "campus" in entry:
                        campus_str = entry["campus"]
                        if isinstance(campus_str, str):
                            try:
                                campus_list = (
                                    eval(campus_str)
                                    if campus_str.startswith("[")
                                    else [campus_str]
                                )
                                campuses.update(campus_list)
                            except:
                                campuses.add(campus_str)

                    if "intake_language" in entry:
                        lang = entry["intake_language"]
                        if lang:
                            languages.add(lang)

                    if "alternance" in entry:
                        alt = entry["alternance"]
                        if alt:
                            alternance_options.add(alt)

                if campuses:
                    markdown += f"**Campuses:** {', '.join(sorted(campuses))}\n\n"
                if languages:
                    markdown += f"**Languages:** {', '.join(sorted(languages))}\n\n"
                if alternance_options:
                    alt_display = []
                    for opt in alternance_options:
                        if opt == "Available":
                            alt_display.append("✅ Available")
                        elif opt == "Not_Available":
                            alt_display.append("❌ Not Available")
                        elif opt == "Alternance_Only":
                            alt_display.append("⚠️ Alternance Only")
                    if alt_display:
                        markdown += f"**Work-Study:** {', '.join(alt_display)}\n\n"

                markdown += "---\n\n"

        return markdown

    def generate_comparison_table(self, programs: List[Dict]) -> str:
        """Generate a comparison table for programs."""
        if not programs:
            return "No programs to compare.\n"

        markdown = "# Program Comparison\n\n"
        markdown += (
            "| Program | School | Type | Price Range | Specializations | Languages |\n"
        )
        markdown += (
            "|---------|--------|------|-------------|----------------|----------|\n"
        )

        for program in programs[:20]:  # Limit to 20 for readability
            name = (
                program.get("program", "Unknown")[:30] + "..."
                if len(program.get("program", "")) > 30
                else program.get("program", "Unknown")
            )
            school = (
                program.get("school", "Unknown")[:25] + "..."
                if len(program.get("school", "")) > 25
                else program.get("school", "Unknown")
            )
            prog_type = program.get("program_type", "Unknown")
            price = program.get("price_range", "N/A")

            # Get specializations
            specializations = program.get("specializations", "none")
            if isinstance(specializations, list):
                spec_text = (
                    ", ".join(specializations)[:30] + "..."
                    if len(", ".join(specializations)) > 30
                    else ", ".join(specializations)
                )
            else:
                spec_text = (
                    specializations[:30] + "..."
                    if len(str(specializations)) > 30
                    else str(specializations)
                )

            # Get languages
            languages = set()
            for year_key in ["year_1", "year_2", "year_3", "year_4", "year_5"]:
                if year_key in program:
                    for entry in program[year_key]:
                        if "intake_language" in entry:
                            lang = entry["intake_language"]
                            if lang:
                                languages.add(lang)
            lang_text = ", ".join(sorted(languages)) if languages else "N/A"

            markdown += f"| {name} | {school} | {prog_type} | {price} | {spec_text} | {lang_text} |\n"

        if len(programs) > 20:
            markdown += f"\n*Showing first 20 of {len(programs)} programs*\n"

        return markdown


def main():
    parser = argparse.ArgumentParser(
        description="Advanced markdown generator with filtering"
    )
    parser.add_argument("data_file", help="Path to the JSON data file")
    parser.add_argument(
        "-o", "--output", default="markdown_advanced", help="Output directory"
    )

    # Filter options
    parser.add_argument("--field", help="Filter by field (e.g., 'Business School')")
    parser.add_argument("--type", help="Filter by program type (e.g., 'MSc')")
    parser.add_argument(
        "--school-type", help="Filter by school type (e.g., 'Grande Ecole')"
    )
    parser.add_argument("--max-price", type=int, help="Maximum price filter")
    parser.add_argument("--min-price", type=int, help="Minimum price filter")
    parser.add_argument("--language", help="Filter by language (e.g., 'English')")
    parser.add_argument(
        "--with-specializations",
        action="store_true",
        help="Only programs with specializations",
    )
    parser.add_argument(
        "--with-alternance",
        action="store_true",
        help="Only programs with work-study options",
    )

    # Output options
    parser.add_argument(
        "--comparison", action="store_true", help="Generate comparison table"
    )
    parser.add_argument("--guide", action="store_true", help="Generate filtered guide")

    args = parser.parse_args()

    generator = AdvancedMarkdownGenerator(args.data_file, args.output)
    generator.load_data()

    # Apply filters
    filtered_programs = generator.filter_programs(
        field=args.field,
        program_type=args.type,
        school_type=args.school_type,
        max_price=args.max_price,
        min_price=args.min_price,
        language=args.language,
        has_specializations=args.with_specializations,
        alternance_available=args.with_alternance,
    )

    print(f"Filtered to {len(filtered_programs)} programs")

    if args.comparison:
        comparison_content = generator.generate_comparison_table(filtered_programs)
        comp_file = os.path.join(args.output, "comparison.md")
        with open(comp_file, "w", encoding="utf-8") as f:
            f.write(comparison_content)
        print(f"Generated comparison table: {comp_file}")

    if args.guide:
        guide_content = generator.generate_filtered_guide(
            field=args.field,
            program_type=args.type,
            max_price=args.max_price,
            language=args.language,
        )
        guide_file = os.path.join(args.output, "filtered_guide.md")
        with open(guide_file, "w", encoding="utf-8") as f:
            f.write(guide_content)
        print(f"Generated filtered guide: {guide_file}")

    # Generate some example guides
    if not (args.comparison or args.guide):
        print("Generating example guides...")

        # Business School programs under €15,000
        business_guide = generator.generate_filtered_guide(
            field="Business School", max_price=15000
        )
        with open(
            os.path.join(args.output, "business_affordable.md"), "w", encoding="utf-8"
        ) as f:
            f.write(business_guide)

        # English programs
        english_guide = generator.generate_filtered_guide(language="English")
        with open(
            os.path.join(args.output, "english_programs.md"), "w", encoding="utf-8"
        ) as f:
            f.write(english_guide)

        # MSc programs comparison
        msc_programs = generator.filter_programs(program_type="MSc")
        msc_comparison = generator.generate_comparison_table(msc_programs)
        with open(
            os.path.join(args.output, "msc_comparison.md"), "w", encoding="utf-8"
        ) as f:
            f.write(msc_comparison)

        print(f"Generated example guides in {args.output}/")


if __name__ == "__main__":
    main()
