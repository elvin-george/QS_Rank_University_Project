import pandas as pd
import logging
import re
from datetime import datetime
import os

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def find_column(df, target):
    """Find a column in the DataFrame by case-insensitive matching."""
    target_lower = target.lower()
    for col in df.columns:
        if col.lower() == target_lower:
            return col
    return None

def check_columns(df, required_columns):
    """Verify critical columns exist, using case-insensitive matching."""
    column_mapping = {}
    logging.info(f"CSV column names: {list(df.columns)}")
    
    for col in required_columns:
        actual_col = find_column(df, col)
        if actual_col:
            column_mapping[col] = actual_col
        elif col in ['Course Name', 'Course Level']:
            logging.error(f"Critical column '{col}' missing.")
            return None
    
    return column_mapping

def is_valid_course(row, required_fields, column_mapping):
    """Check if a course is valid based on key fields and stricter criteria."""
    for field in required_fields:
        if field not in column_mapping:
            continue
        actual_field = column_mapping[field]
        try:
            value = row[actual_field]
            if pd.isna(value) or str(value).strip() == '' or str(value).lower() in ['unknown', 'nan']:
                return False
        except KeyError:
            logging.error(f"KeyError accessing field {actual_field} in row: {row.to_dict()}")
            return False
    
    course_name_field = column_mapping.get('Course Name', 'Course Name')
    course_name = str(row.get(course_name_field, '')).lower()
    
    invalid_patterns = [
        r'faq', r'frequently asked', r'blog', r'general inquiries', r'visit', r'tour',
        r'career', r'community', r'cross-registration', r'services', r'handbook',
        r'fellowship', r'activities', r'launch', r'resources', r'student life',
        r'admissions', r'registrar', r'consumer', r'calendar', r'writes', r'winter term',
        r'fast facts', r'academic experience', r'virtual', r'propose', r'field method',
        r'section experience', r'case method', r'people', r'^programs$', r'^academics$',
        r'take a course', r'joint degree programs', r'undergraduate degrees',
        r'graduate degrees', r'honorary degrees', r'academic programs',
        r'phd programs', r'undergraduate programs', r'graduate programs',
        r'for boston and cambridge', r'high school', r'j.d. program',
        r'joint degrees and special programs', r'graduate admissions',
        r'degree programs', r'research programs', r'pre-law', r'll.m. program',
        r's.j.d. program', r'joint degree program in', r'coordinated jd/phd',
        r'harvard law school and university of cambridge'
    ]
    
    if any(re.search(pattern, course_name, re.IGNORECASE) for pattern in invalid_patterns):
        return False
    
    academic_indicators = ['degree', 'certificate', 'master', 'bachelor', 'doctor', 'program']
    if not any(indicator in course_name for indicator in academic_indicators):
        return False
    
    return True

def clean_tuition(tuition):
    """Clean tuition fee by handling nan, ranges, and formatting."""
    if pd.isna(tuition) or str(tuition).strip().lower() in ['', 'nan', 'unknown']:
        return 'Not Specified'
    
    tuition = str(tuition).replace('/year', '').replace('(varies)', '').replace('(2025-26)', '').strip()
    
    if '-' in tuition:
        try:
            low, high = tuition.split('-')
            low = float(low.replace('$', '').replace(',', '').strip())
            high = float(high.replace('$', '').replace(',', '').strip())
            return f"${low:,.0f}-${high:,.0f}"
        except ValueError:
            return 'Not Specified'
    
    try:
        value = float(tuition.replace('$', '').replace(',', '').strip())
        return f"${value:,.0f}"
    except ValueError:
        return 'Not Specified'

def map_discipline(discipline, course_name=''):
    """Map vague or invalid disciplines to meaningful categories based on course name."""
    if pd.isna(discipline) or str(discipline).strip().lower() in ['', 'unknown', 'nan']:
        discipline = 'unknown'
    
    discipline = str(discipline).lower().strip()
    course_name_lower = course_name.lower()
    
    # Infer discipline from course name if discipline is vague
    if discipline in ['unknown', 'the', 'people', 'academics', 'frequently', 'global', 'campus', 
                      'general', 'fast', 'virtual', 'visit', 'career', 'community', 
                      'cross-registration', 'services', 'student', 'summer', 'activities', 
                      'launch', 'winter', 'fellowships', 'propose', 'mba', 'take', 'joint']:
        if 'law' in course_name_lower or 'juris' in course_name_lower:
            return 'Law'
        elif 'business' in course_name_lower or 'mba' in course_name_lower:
            return 'Business'
        elif 'medicine' in course_name_lower or 'health' in course_name_lower:
            return 'Medicine'
        elif 'engineering' in course_name_lower or 'systems' in course_name_lower:
            return 'Engineering'
        elif 'computer science' in course_name_lower or 'data science' in course_name_lower:
            return 'Computer Science'
        elif 'biology' in course_name_lower or 'biotechnology' in course_name_lower:
            return 'Biology'
        elif 'psychology' in course_name_lower:
            return 'Psychology'
        elif 'sustainability' in course_name_lower:
            return 'Environmental Studies'
        else:
            return 'General Studies'
    
    discipline_map = {
        'applying': 'Premedical',
        'equity': 'Social Sciences',
        'artificial': 'Computer Science',
        'data': 'Data Science',
        'front': 'Web Development',
        'environmental': 'Environmental Studies',
        'bachelor': 'Liberal Arts',
        'corporate': 'Business',
        'american': 'Literature',
        'health': 'Public Health',
        'innovation': 'Entrepreneurship',
        'back': 'Web Development',
        'learning': 'Education',
        'international': 'International Relations',
        'digital': 'Digital Media',
        'bioinformatics': 'Bioinformatics',
        'professional': 'Professional Studies',
        'undergraduate': 'General Studies',
        'graduate': 'General Studies',
        'sustainability': 'Environmental Studies',
        'creative': 'Creative Writing',
        'management': 'Business',
        'psychology': 'Psychology',
        'journalism': 'Journalism',
        'premedical': 'Premedical',
        'systems': 'Engineering',
        'computer': 'Computer Science',
        'biotechnology': 'Biotechnology',
        'government': 'Government',
        'microcertificates': 'General Studies',
        'religion': 'Religion',
        'history': 'History',
        'finance': 'Finance',
        'mathematics': 'Mathematics',
        'museum': 'Museum Studies',
        'english': 'English',
        'biology': 'Biology',
        'anthropology': 'Anthropology',
        'industrial-organizational': 'Psychology',
        'life': 'Life Sciences',
        'recruitment': 'Human Resources',
        'hls': 'Law',
        'harvard': 'Law',
        'financial': 'Finance'
    }
    
    return discipline_map.get(discipline, discipline.capitalize())

def clean_generic_field(value, default='Not Specified'):
    """Clean generic fields by replacing invalid values."""
    if pd.isna(value) or str(value).strip().lower() in ['', 'nan', 'unknown']:
        return default
    return str(value).strip()

def infer_duration(course_level, course_name=''):
    """Infer course duration based on course level and name."""
    course_level = str(course_level).lower().strip()
    course_name_lower = course_name.lower()
    
    if 'bachelor' in course_name_lower or course_level == 'undergraduate':
        return '4 years'
    elif 'master' in course_name_lower or course_level == 'postgraduate':
        if 'mba' in course_name_lower:
            return '2 years'
        elif 'juris doctor' in course_name_lower:
            return '3 years'
        elif 'public health' in course_name_lower:
            return '1-2 years'
        return '1-2 years'
    elif 'certificate' in course_name_lower or course_level == 'continuing education (ug/pg)':
        return '6 months-1 year'
    return 'Not Specified'

def infer_intakes(course_level, course_name=''):
    """Infer intakes based on course level and name."""
    course_level = str(course_level).lower().strip()
    course_name_lower = course_name.lower()
    
    if 'certificate' in course_name_lower or course_level == 'continuing education (ug/pg)':
        return 'Multiple (Fall, Spring, Summer)'
    elif 'summer' in course_name_lower:
        return 'Summer'
    return 'Fall (September)'

def enhance_course(row, column_mapping, original_columns):
    """Enhance a course by cleaning and filling all original columns."""
    enhanced = row.copy()
    
    # Clean and fill key columns
    tuition_field = column_mapping.get('Tuition Fee')
    if tuition_field and tuition_field in row:
        enhanced[tuition_field] = clean_tuition(row[tuition_field])
    
    discipline_field = column_mapping.get('Discipline')
    course_name_field = column_mapping.get('Course Name', 'Course Name')
    if discipline_field and discipline_field in row:
        enhanced[discipline_field] = map_discipline(row[discipline_field], row[course_name_field])
    
    duration_field = column_mapping.get('Course Duration')
    if duration_field and duration_field in row:
        duration = clean_generic_field(row[duration_field], None)
        if duration == 'Not Specified' or pd.isna(duration):
            course_level_field = column_mapping.get('Course Level', 'Course Level')
            enhanced[duration_field] = infer_duration(row[course_level_field], row[course_name_field])
        else:
            enhanced[duration_field] = duration
    
    intakes_field = column_mapping.get('INTAKES')
    if intakes_field and intakes_field in row:
        intakes = clean_generic_field(row[intakes_field], None)
        if intakes == 'Not Specified' or pd.isna(intakes) or len(str(intakes)) > 50:
            course_level_field = column_mapping.get('Course Level', 'Course Level')
            enhanced[intakes_field] = infer_intakes(row[course_level_field], row[course_name_field])
        else:
            enhanced[intakes_field] = intakes
    
    # Clean and fill all other original columns
    for col in original_columns:
        if col in column_mapping.values():
            continue  # Already handled key columns
        if col in enhanced:
            if pd.isna(enhanced[col]) or str(enhanced[col]).strip().lower() in ['', 'nan', 'unknown']:
                # Assign defaults based on likely column type
                if 'credit' in col.lower() or 'hour' in col.lower():
                    enhanced[col] = '0'
                elif 'date' in col.lower() or 'deadline' in col.lower():
                    enhanced[col] = 'Not Specified'
                elif 'fee' in col.lower() or 'cost' in col.lower():
                    enhanced[col] = 'Not Specified'
                else:
                    enhanced[col] = 'Not Specified'
            else:
                enhanced[col] = str(enhanced[col]).strip()
    
    return enhanced

def process_csv(file_path):
    """Read and process the harvard_courses.csv file."""
    if not os.path.exists(file_path):
        logging.error(f"File {file_path} not found.")
        new_path = input("Please enter the correct path to harvard_courses.csv: ")
        if not os.path.exists(new_path):
            logging.error(f"File {new_path} also not found. Aborting.")
            return []
        file_path = new_path

    try:
        df = pd.read_csv(file_path, encoding='utf-8')
        logging.info(f"Loaded {len(df)} rows with {len(df.columns)} columns from {file_path}")
        
        required_columns = ['Course Name', 'Course Level', 'Tuition Fee', 'Discipline', 'INTAKES', 'Course Duration']
        column_mapping = check_columns(df, required_columns)
        if not column_mapping:
            return []
        
        # Store original columns
        original_columns = df.columns.tolist()
        
        # Deduplicate courses based on Course Name and Course Level
        course_name_field = column_mapping.get('Course Name', 'Course Name')
        course_level_field = column_mapping.get('Course Level', 'Course Level')
        df['name_level'] = df[course_name_field].astype(str) + '|' + df[course_level_field].astype(str)
        df = df.drop_duplicates(subset='name_level').drop(columns=['name_level'])
        logging.info(f"After deduplication, {len(df)} rows remain.")

        recognized_courses = []
        critical_fields = ['Course Name', 'Course Level']
        for index, row in df.iterrows():
            course_name = row.get(course_name_field, 'Unknown')
            if is_valid_course(row, critical_fields, column_mapping):
                enhanced_row = enhance_course(row, column_mapping, original_columns)
                recognized_courses.append(enhanced_row)
                logging.info(f"Enhanced course: {course_name} ({row.get(course_level_field, 'Unknown')})")
            else:
                logging.warning(f"Course not recognized: {course_name} ({row.get(course_level_field, 'Unknown')}). Skipping.")
        
        return recognized_courses, original_columns, column_mapping
    except UnicodeDecodeError:
        logging.error("Encoding error. Trying with 'latin1' encoding.")
        try:
            df = pd.read_csv(file_path, encoding='latin1')
            logging.info(f"Loaded {len(df)} rows with {len(df.columns)} columns from {file_path} with latin1 encoding")
            column_mapping = check_columns(df, required_columns)
            if not column_mapping:
                return []
            
            original_columns = df.columns.tolist()
            
            df['name_level'] = df[course_name_field].astype(str) + '|' + df[course_level_field].astype(str)
            df = df.drop_duplicates(subset='name_level').drop(columns=['name_level'])
            logging.info(f"After deduplication, {len(df)} rows remain.")
            
            recognized_courses = []
            for index, row in df.iterrows():
                course_name = row.get(course_name_field, 'Unknown')
                if is_valid_course(row, critical_fields, column_mapping):
                    enhanced_row = enhance_course(row, column_mapping, original_columns)
                    recognized_courses.append(enhanced_row)
                    logging.info(f"Enhanced course: {course_name} ({row.get(course_level_field, 'Unknown')})")
                else:
                    logging.warning(f"Course not recognized: {course_name} ({row.get(course_level_field, 'Unknown')}). Skipping.")
            return recognized_courses, original_columns, column_mapping
        except Exception as e:
            logging.error(f"Error processing CSV with latin1 encoding: {str(e)}")
            return [], [], {}
    except Exception as e:
        logging.error(f"Error processing CSV: {str(e)}")
        return [], [], {}

def save_enhanced_csv(courses, column_mapping, original_columns, output_path):
    """Save enhanced courses to a CSV file with only original columns."""
    if not courses:
        logging.warning("No courses to save to CSV.")
        return
    
    data = []
    for course in courses:
        row = {}
        for col in original_columns:
            # Use mapped column name if available
            mapped_col = next((k for k, v in column_mapping.items() if v == col), col)
            row[col] = course.get(col, 'Not Specified')
        data.append(row)
    
    df = pd.DataFrame(data, columns=original_columns)
    df.to_csv(output_path, index=False, encoding='utf-8')
    logging.info(f"Enhanced courses saved to {output_path} with {len(original_columns)} columns")

def generate_report(courses, column_mapping):
    """Generate a Markdown report summarizing recognized courses."""
    report = "# Harvard Courses Summary\n\n"
    report += f"**Generated on**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    report += f"**Total Recognized Courses**: {len(courses)}\n\n"
    
    for course in courses:
        course_name_field = column_mapping.get('Course Name', 'Course Name')
        report += "## Course: {}\n".format(course.get(course_name_field, 'Unknown'))
        report += f"- **Level**: {course.get(column_mapping.get('Course Level', 'Course Level'), 'Unknown')}\n"
        report += f"- **Discipline**: {course.get(column_mapping.get('Discipline', 'Discipline'), 'Unknown')}\n"
        report += f"- **Tuition Fee**: {course.get(column_mapping.get('Tuition Fee', 'Tuition Fee'), 'Not Specified')}\n"
        report += f"- **Intakes**: {course.get(column_mapping.get('INTAKES', 'INTAKES'), 'Not Specified')}\n"
        report += f"- **Duration**: {course.get(column_mapping.get('Course Duration', 'Course Duration'), 'Not Specified')}\n\n"
    
    return report

def main():
    file_path = r"D:\python\Harvard University\harvard_courses.csv"
    recognized_courses, original_columns, column_mapping = process_csv(file_path)
    
    if recognized_courses:
        # Generate and save Markdown report
        report = generate_report(recognized_courses, column_mapping)
        with open("harvard_courses_report.md", "w", encoding="utf-8") as f:
            f.write(report)
        logging.info("Report generated: harvard_courses_report.md")
        
        # Save enhanced courses to CSV with original columns
        save_enhanced_csv(recognized_courses, column_mapping, original_columns, "enhanced_harvard_courses.csv")
    else:
        logging.warning("No valid courses found to generate report or CSV.")

if __name__ == "__main__":
    main()