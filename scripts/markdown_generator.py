#!/usr/bin/env python3
"""
Markdown Generator for Educational Programs

This script generates comprehensive markdown descriptions for educational programs
using the enhanced JSON data that includes specializations, price ranges, and program types.
"""

import json
import os
from typing import Dict, List, Any, Optional
import re


class ProgramMarkdownGenerator:
    """Generates markdown descriptions for educational programs."""
    
    def __init__(self, data_file: str, output_dir: str = "markdown_output"):
        """
        Initialize the markdown generator.
        
        Args:
            data_file: Path to the JSON file containing program data
            output_dir: Directory to save generated markdown files
        """
        self.data_file = data_file
        self.output_dir = output_dir
        self.programs = []
        
        # Create output directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
    def load_data(self) -> None:
        """Load program data from JSON file."""
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                self.programs = json.load(f)
            print(f"Loaded {len(self.programs)} programs from {self.data_file}")
        except FileNotFoundError:
            print(f"Error: File {self.data_file} not found")
            raise
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON in {self.data_file}: {e}")
            raise
    
    def clean_filename(self, text: str) -> str:
        """Create a clean filename from program name."""
        # Remove or replace problematic characters
        clean = re.sub(r'[^\w\s-]', '', text)
        clean = re.sub(r'[-\s]+', '-', clean)
        return clean.strip('-').lower()
    
    def format_specializations(self, specializations: Any) -> str:
        """Format specializations for markdown display."""
        if not specializations or specializations == "no specializations":
            return "No specific specializations available"
        
        if isinstance(specializations, list):
            if len(specializations) == 1:
                return f"**Specialization:** {specializations[0]}"
            else:
                formatted = "\n".join([f"- {spec}" for spec in specializations])
                return f"**Specializations:**\n{formatted}"
        else:
            return f"**Specialization:** {specializations}"
    
    def format_campus_info(self, year_data: List[Dict]) -> str:
        """Extract and format campus information from year data."""
        if not year_data:
            return "Campus information not available"
        
        all_campuses = set()
        for entry in year_data:
            if 'campus' in entry:
                campus_str = entry['campus']
                if isinstance(campus_str, str):
                    # Parse the string representation of list
                    try:
                        campus_list = eval(campus_str) if campus_str.startswith('[') else [campus_str]
                        all_campuses.update(campus_list)
                    except:
                        all_campuses.add(campus_str)
                elif isinstance(campus_str, list):
                    all_campuses.update(campus_str)
        
        if all_campuses:
            return f"**Campuses:** {', '.join(sorted(all_campuses))}"
        return "Campus information not available"
    
    def format_duration_info(self, year_data: List[Dict]) -> str:
        """Extract and format duration information."""
        if not year_data:
            return ""
        
        durations = set()
        for entry in year_data:
            if 'duration' in entry:
                duration = entry['duration']
                if duration:
                    try:
                        duration_float = float(duration)
                        if duration_float == int(duration_float):
                            duration_str = f"{int(duration_float)} year{'s' if int(duration_float) > 1 else ''}"
                        else:
                            duration_str = f"{duration_float} year{'s' if duration_float > 1 else ''}"
                        durations.add(duration_str)
                    except (ValueError, TypeError):
                        durations.add(f"{duration} year(s)")
        
        if durations:
            return f"**Duration:** {', '.join(sorted(durations))}"
        return ""
    
    def format_entry_requirements(self, year_data: List[Dict]) -> str:
        """Extract and format entry level requirements."""
        if not year_data:
            return ""
        
        entry_levels = set()
        for entry in year_data:
            if 'entry_level' in entry:
                level_str = entry['entry_level']
                if isinstance(level_str, str):
                    try:
                        level_list = eval(level_str) if level_str.startswith('[') else [level_str]
                        entry_levels.update(level_list)
                    except:
                        entry_levels.add(level_str)
                elif isinstance(level_str, list):
                    entry_levels.update(level_str)
        
        if entry_levels:
            return f"**Entry Requirements:** {', '.join(sorted(entry_levels))}"
        return ""
    
    def format_language_info(self, year_data: List[Dict]) -> str:
        """Extract and format language information."""
        if not year_data:
            return ""
        
        languages = set()
        for entry in year_data:
            if 'intake_language' in entry:
                lang = entry['intake_language']
                if lang:
                    languages.add(lang)
        
        if languages:
            return f"**Language:** {', '.join(sorted(languages))}"
        return ""
    
    def format_alternance_info(self, year_data: List[Dict]) -> str:
        """Extract and format alternance (work-study) information."""
        if not year_data:
            return ""
        
        alternance_options = set()
        for entry in year_data:
            if 'alternance' in entry:
                alt = entry['alternance']
                if alt:
                    alternance_options.add(alt)
        
        if alternance_options:
            status_map = {
                'Available': '✅ Available',
                'Not_Available': '❌ Not Available',
                'Alternance_Only': '⚠️ Alternance Only'
            }
            formatted = [status_map.get(status, status) for status in alternance_options]
            return f"**Work-Study (Alternance):** {', '.join(formatted)}"
        return ""
    
    def generate_program_markdown(self, program: Dict[str, Any]) -> str:
        """Generate markdown content for a single program."""
        # Extract basic information
        program_name = program.get('program', 'Unknown Program')
        school = program.get('school', 'Unknown School')
        description = program.get('program_description', 'No description available')
        rank = program.get('rank', 'Not ranked')
        price_range = program.get('price_range', 'Price not available')
        school_type = program.get('school_type', 'Unknown')
        field = program.get('field', 'Unknown Field')
        program_type = program.get('program_type', 'Unknown Type')
        
        # Combine year data for comprehensive information
        all_year_data = []
        for year_key in ['year_1', 'year_2', 'year_3', 'year_4', 'year_5']:
            if year_key in program:
                all_year_data.extend(program[year_key])
        
        # Start building markdown
        markdown = f"# {program_name}\n\n"
        
        # Add metadata badges
        markdown += "## 📊 Program Overview\n\n"
        markdown += f"| Field | Value |\n"
        markdown += f"|-------|-------|\n"
        markdown += f"| **School** | {school} |\n"
        markdown += f"| **Program Type** | {program_type} |\n"
        markdown += f"| **Field** | {field} |\n"
        markdown += f"| **School Type** | {school_type} |\n"
        
        if rank and rank != "0" and rank != "":
            markdown += f"| **Ranking** | {rank} |\n"
        
        markdown += f"| **Price Range** | {price_range} |\n\n"
        
        # Add description
        markdown += "## 📝 Program Description\n\n"
        markdown += f"{description}\n\n"
        
        # Add specializations
        markdown += "## 🎯 Specializations\n\n"
        markdown += f"{self.format_specializations(program.get('specializations'))}\n\n"
        
        # Add practical information
        markdown += "## 📍 Practical Information\n\n"
        
        campus_info = self.format_campus_info(all_year_data)
        if campus_info:
            markdown += f"{campus_info}\n\n"
        
        duration_info = self.format_duration_info(all_year_data)
        if duration_info:
            markdown += f"{duration_info}\n\n"
        
        entry_req = self.format_entry_requirements(all_year_data)
        if entry_req:
            markdown += f"{entry_req}\n\n"
        
        language_info = self.format_language_info(all_year_data)
        if language_info:
            markdown += f"{language_info}\n\n"
        
        alternance_info = self.format_alternance_info(all_year_data)
        if alternance_info:
            markdown += f"{alternance_info}\n\n"
        
        # Add detailed year-by-year information if available
        if all_year_data:
            markdown += "## 📅 Detailed Program Information\n\n"
            
            for year_num in range(1, 6):
                year_key = f"year_{year_num}"
                if year_key in program and program[year_key]:
                    markdown += f"### Year {year_num}\n\n"
                    year_data = program[year_key]
                    
                    for i, entry in enumerate(year_data, 1):
                        if len(year_data) > 1:
                            markdown += f"**Option {i}:**\n\n"
                        
                        markdown += "| Attribute | Value |\n"
                        markdown += "|-----------|-------|\n"
                        
                        for key, value in entry.items():
                            if key and value:
                                # Format the key for display
                                display_key = key.replace('_', ' ').title()
                                if key == 'price':
                                    value = f"€{value}" if value != "0" else "Free (Alternance)"
                                elif key == 'duration':
                                    try:
                                        duration_float = float(value)
                                        if duration_float == int(duration_float):
                                            value = f"{int(duration_float)} year{'s' if int(duration_float) > 1 else ''}"
                                        else:
                                            value = f"{duration_float} year{'s' if duration_float > 1 else ''}"
                                    except (ValueError, TypeError):
                                        value = f"{value} year(s)"
                                elif key == 'alternance':
                                    status_map = {
                                        'Available': '✅ Available',
                                        'Not_Available': '❌ Not Available',
                                        'Alternance_Only': '⚠️ Alternance Only'
                                    }
                                    value = status_map.get(value, value)
                                
                                markdown += f"| {display_key} | {value} |\n"
                        
                        markdown += "\n"
        
        # Add footer with generation info
        markdown += "---\n\n"
        markdown += "*Generated automatically from program database*\n"
        
        return markdown
    
    def generate_index_markdown(self) -> str:
        """Generate an index markdown file with all programs."""
        markdown = "# Educational Programs Directory\n\n"
        markdown += f"*Total Programs: {len(self.programs)}*\n\n"
        
        # Group by field
        by_field = {}
        by_type = {}
        by_school_type = {}
        
        for program in self.programs:
            field = program.get('field', 'Unknown Field')
            prog_type = program.get('program_type', 'Unknown Type')
            school_type = program.get('school_type', 'Unknown')
            
            if field not in by_field:
                by_field[field] = []
            by_field[field].append(program)
            
            if prog_type not in by_type:
                by_type[prog_type] = []
            by_type[prog_type].append(program)
            
            if school_type not in by_school_type:
                by_school_type[school_type] = []
            by_school_type[school_type].append(program)
        
        # Add quick stats
        markdown += "## 📊 Quick Statistics\n\n"
        markdown += f"- **Fields of Study:** {len(by_field)}\n"
        markdown += f"- **Program Types:** {len(by_type)}\n"
        markdown += f"- **School Types:** {len(by_school_type)}\n\n"
        
        # Programs by field
        markdown += "## 🎓 Programs by Field\n\n"
        for field, programs in sorted(by_field.items()):
            markdown += f"### {field} ({len(programs)} programs)\n\n"
            for program in sorted(programs, key=lambda x: x.get('program', '')):
                program_name = program.get('program', 'Unknown Program')
                school = program.get('school', 'Unknown School')
                price_range = program.get('price_range', 'Price not available')
                filename = self.clean_filename(program_name)
                
                markdown += f"- **[{program_name}](./{filename}.md)** - {school} | {price_range}\n"
            markdown += "\n"
        
        # Programs by type
        markdown += "## 📚 Programs by Type\n\n"
        for prog_type, programs in sorted(by_type.items()):
            markdown += f"### {prog_type} ({len(programs)} programs)\n\n"
            for program in sorted(programs, key=lambda x: x.get('program', '')):
                program_name = program.get('program', 'Unknown Program')
                school = program.get('school', 'Unknown School')
                filename = self.clean_filename(program_name)
                
                markdown += f"- **[{program_name}](./{filename}.md)** - {school}\n"
            markdown += "\n"
        
        return markdown
    
    def generate_all_markdown(self) -> None:
        """Generate markdown files for all programs and create an index."""
        if not self.programs:
            self.load_data()
        
        print(f"Generating markdown files for {len(self.programs)} programs...")
        
        # Generate individual program files
        for i, program in enumerate(self.programs, 1):
            program_name = program.get('program', f'Unknown Program {i}')
            filename = self.clean_filename(program_name)
            
            # Ensure filename is not empty
            if not filename:
                filename = f"program_{i}"
            
            markdown_content = self.generate_program_markdown(program)
            
            output_file = os.path.join(self.output_dir, f"{filename}.md")
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(markdown_content)
            
            if i % 100 == 0:
                print(f"Generated {i}/{len(self.programs)} files...")
        
        # Generate index file
        index_content = self.generate_index_markdown()
        index_file = os.path.join(self.output_dir, "README.md")
        with open(index_file, 'w', encoding='utf-8') as f:
            f.write(index_content)
        
        print(f"✅ Generated {len(self.programs)} program files and index in '{self.output_dir}'")
    
    def generate_summary_stats(self) -> str:
        """Generate summary statistics as markdown."""
        if not self.programs:
            self.load_data()
        
        # Count various categories
        stats = {
            'total_programs': len(self.programs),
            'fields': {},
            'program_types': {},
            'school_types': {},
            'price_ranges': {},
            'specializations_count': 0,
            'with_alternance': 0,
            'schools': set()
        }
        
        for program in self.programs:
            # Count fields
            field = program.get('field', 'Unknown')
            stats['fields'][field] = stats['fields'].get(field, 0) + 1
            
            # Count program types
            prog_type = program.get('program_type', 'Unknown')
            stats['program_types'][prog_type] = stats['program_types'].get(prog_type, 0) + 1
            
            # Count school types
            school_type = program.get('school_type', 'Unknown')
            stats['school_types'][school_type] = stats['school_types'].get(school_type, 0) + 1
            
            # Count schools
            school = program.get('school')
            if school:
                stats['schools'].add(school)
            
            # Count specializations
            specializations = program.get('specializations')
            if specializations and specializations != "no specializations":
                stats['specializations_count'] += 1
            
            # Check for alternance
            for year_key in ['year_1', 'year_2', 'year_3', 'year_4', 'year_5']:
                if year_key in program:
                    for entry in program[year_key]:
                        if entry.get('alternance') in ['Available', 'Alternance_Only']:
                            stats['with_alternance'] += 1
                            break
        
        # Generate markdown
        markdown = "# Educational Programs Statistics\n\n"
        markdown += f"**Total Programs:** {stats['total_programs']}\n\n"
        markdown += f"**Total Schools:** {len(stats['schools'])}\n\n"
        markdown += f"**Programs with Specializations:** {stats['specializations_count']}\n\n"
        markdown += f"**Programs with Work-Study Options:** {stats['with_alternance']}\n\n"
        
        # Fields breakdown
        markdown += "## 📊 Distribution by Field\n\n"
        for field, count in sorted(stats['fields'].items(), key=lambda x: x[1], reverse=True):
            percentage = (count / stats['total_programs']) * 100
            markdown += f"- **{field}:** {count} programs ({percentage:.1f}%)\n"
        markdown += "\n"
        
        # Program types breakdown
        markdown += "## 🎓 Distribution by Program Type\n\n"
        for prog_type, count in sorted(stats['program_types'].items(), key=lambda x: x[1], reverse=True):
            percentage = (count / stats['total_programs']) * 100
            markdown += f"- **{prog_type}:** {count} programs ({percentage:.1f}%)\n"
        markdown += "\n"
        
        # School types breakdown
        markdown += "## 🏫 Distribution by School Type\n\n"
        for school_type, count in sorted(stats['school_types'].items(), key=lambda x: x[1], reverse=True):
            percentage = (count / stats['total_programs']) * 100
            markdown += f"- **{school_type}:** {count} programs ({percentage:.1f}%)\n"
        markdown += "\n"
        
        return markdown


def main():
    """Main function to run the markdown generator."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate markdown descriptions for educational programs")
    parser.add_argument("data_file", help="Path to the JSON data file")
    parser.add_argument("-o", "--output", default="markdown_output", help="Output directory for markdown files")
    parser.add_argument("--stats-only", action="store_true", help="Generate only statistics")
    parser.add_argument("--index-only", action="store_true", help="Generate only index file")
    
    args = parser.parse_args()
    
    generator = ProgramMarkdownGenerator(args.data_file, args.output)
    
    try:
        generator.load_data()
        
        if args.stats_only:
            stats_content = generator.generate_summary_stats()
            stats_file = os.path.join(args.output, "statistics.md")
            os.makedirs(args.output, exist_ok=True)
            with open(stats_file, 'w', encoding='utf-8') as f:
                f.write(stats_content)
            print(f"✅ Generated statistics in '{stats_file}'")
        
        elif args.index_only:
            index_content = generator.generate_index_markdown()
            index_file = os.path.join(args.output, "README.md")
            os.makedirs(args.output, exist_ok=True)
            with open(index_file, 'w', encoding='utf-8') as f:
                f.write(index_content)
            print(f"✅ Generated index in '{index_file}'")
        
        else:
            generator.generate_all_markdown()
            
            # Also generate statistics
            stats_content = generator.generate_summary_stats()
            stats_file = os.path.join(args.output, "statistics.md")
            with open(stats_file, 'w', encoding='utf-8') as f:
                f.write(stats_content)
            print(f"✅ Also generated statistics in '{stats_file}'")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
