from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException, InvalidSessionIdException
import pandas as pd
import time
import os
from datetime import datetime

# Configuration
EDGE_DRIVER_PATH = r'C:\WebDrivers\msedgedriver.exe'  # Update with your EdgeDriver path
OUTPUT_DIR = r'D:\python\Data'  # Output directory
if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)
PROGRAM_FINDER_BASE = 'https://www.harvard.edu/programs/'
UG_URL = f'{PROGRAM_FINDER_BASE}?degree_levels=undergraduate'
PG_URL = f'{PROGRAM_FINDER_BASE}?degree_levels=graduate'
SCHOOL_URLS = [
    ('continuing_education', 'https://extension.harvard.edu/academics/graduate-degrees'),
    ('kennedy', 'https://www.hks.harvard.edu/educational-programs/masters-programs'),
    ('education', 'https://www.gse.harvard.edu/academics/masters'),
    ('medical', 'https://meded.hms.harvard.edu/masters-programs'),
    ('seas', 'https://www.seas.harvard.edu/academics/graduate'),
    ('business', 'https://www.hbs.edu/mba/academics/curriculum'),
    ('law', 'https://hls.harvard.edu/academics/degree-programs')
]

# Initialize WebDriver
def initialize_driver():
    """Initialize or reinitialize the Edge WebDriver."""
    try:
        service = Service(EDGE_DRIVER_PATH)
        options = webdriver.EdgeOptions()
        # options.add_argument('--headless')  # Uncomment for headless mode
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        driver = webdriver.Edge(service=service, options=options)
        driver.set_page_load_timeout(120)
        return driver
    except Exception as e:
        print(f"Error initializing WebDriver: {e}")
        return None

driver = initialize_driver()
if not driver:
    print("Failed to initialize WebDriver. Exiting.")
    exit(1)

# AI Content Generation with Grok
def generate_course_content(course_name, course_level, discipline, area_of_study, field):
    """Generate content for missing fields using AI (Grok)."""
    # Sample AI responses for demonstration (expand with prompts from grok_prompts_20250517_075745.txt)
    ai_responses = {
        'J.D. Program': {
            'INTAKES': 'Fall (September)',
            'Course Duration': '3 years',
            'APPLICATION DEADLINE': 'February 15',
            'OVERALL REQUIRED SCORE': 'CBSE/ISC 90%+, LSAT 170+, TOEFL iBT 100 or IELTS 7.0',
            'JOB ROLE GUARANTEED': 'No',
            'TOP RECRUITERS': 'Skadden, Wachtell, Cravath, Big Law, Federal Judiciary',
            'SCHOLARSHIPS': 'HLS need-based aid (up to 100% tuition), Low Income Protection Plan, merit-based fellowships. Indian students: apply by April 15.'
        },
        'Generic Bachelor’s': {  # Placeholder for UG courses
            'INTAKES': 'Fall (September)',
            'Course Duration': '4 years',
            'APPLICATION DEADLINE': 'January 1',
            'OVERALL REQUIRED SCORE': 'CBSE/ISC 85%+, SAT 1460+ or ACT 33+, TOEFL iBT 100 or IELTS 7.0',
            'JOB ROLE GUARANTEED': 'No',
            'TOP RECRUITERS': 'Google, Goldman Sachs, McKinsey, Non-profits, Academia',
            'SCHOLARSHIPS': 'Need-based aid (up to 100% tuition), Harvard Financial Aid Initiative for Indian students. Apply by February 1.'
        },
        'Generic Master’s': {  # Placeholder for PG courses
            'INTAKES': 'Fall (September)',
            'Course Duration': '1-2 years',
            'APPLICATION DEADLINE': 'December 1 - January 5',
            'OVERALL REQUIRED SCORE': 'First-class Bachelor’s (3.5/4.0 GPA), GRE 320+ or GMAT 700+, TOEFL iBT 100 or IELTS 7.0',
            'JOB ROLE GUARANTEED': 'No',
            'TOP RECRUITERS': 'McKinsey, BCG, Deloitte, Tech firms, NGOs',
            'SCHOLARSHIPS': 'Need-based grants, merit-based fellowships, external scholarships (e.g., Fulbright for Indian students). Apply by January 15.'
        }
    }

    # Select response based on course name or level
    if course_name == 'J.D. Program':
        response_key = 'J.D. Program'
    elif course_level == 'Undergraduate':
        response_key = 'Generic Bachelor’s'
    else:
        response_key = 'Generic Master’s'

    return ai_responses.get(response_key, {}).get(field, 'N/A')

def get_course_links(url, course_type, driver):
    """Retrieve unique course links from the specified URL, handling pagination."""
    links = []
    current_driver = driver
    page = 1
    max_pages = 5
    while page <= max_pages:
        page_url = f"{url}&page={page}" if page > 1 else url
        try:
            current_driver.get(page_url)
            WebDriverWait(current_driver, 60).until(
                EC.presence_of_all_elements_located((By.TAG_NAME, "body"))
            )
            for _ in range(5):
                current_driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(3)
            course_elements = current_driver.find_elements(By.CSS_SELECTOR, "a[href*='/programs/'], a[href*='/academics/'], a[href*='/degree-programs/'], a[href*='/masters/'], a[href*='/mba/'], a[class*='program-link'], a[class*='degree-link'], a[class*='program-item'], .program-card a, .degree-program a, .program-list a, .program a, .degree a")
            print(f"Found {len(course_elements)} potential course links for {course_type} on page {page}")
            page_links = []
            for el in course_elements:
                href = el.get_attribute('href')
                if href and href.startswith('https://') and any(x in href for x in ['harvard.edu', 'hbs.edu', 'hls.edu']):
                    if not any(x in href.lower() for x in ['overview', 'admissions', 'apply', 'faculty', 'study-abroad', 'take-a-course', 'contact', 'events', 'page=', 'degree_levels', 'curriculum', 'requirements', 'about', 'news']):
                        page_links.append((href, course_type))
            page_links = list(set(page_links))
            print(f"Filtered to {len(page_links)} unique course links for {course_type} on page {page}")
            links.extend(page_links)
            try:
                next_button = current_driver.find_element(By.CSS_SELECTOR, "a[aria-label*='next page'], a[class*='next'], a[rel='next'], a[class*='pagination-next']")
                if not next_button.is_enabled():
                    break
            except NoSuchElementException:
                break
            page += 1
        except (TimeoutException, InvalidSessionIdException) as e:
            print(f"Error loading {course_type} courses on page {page}: {e}")
            current_driver.quit()
            new_driver = initialize_driver()
            if not new_driver:
                print("Failed to reinitialize WebDriver. Exiting.")
                return links, current_driver
            current_driver = new_driver
            continue
        except Exception as e:
            print(f"Unexpected error loading {course_type} courses on page {page}: {e}")
            break
    links = list(set(links))
    print(f"Total filtered to {len(links)} unique course links for {course_type}")
    return links, current_driver

def scrape_course_details(course_url, course_type, driver, retries=2):
    """Scrape detailed course information and enhance with AI-generated content."""
    current_driver = driver
    for attempt in range(retries):
        try:
            current_driver.get(course_url)
            WebDriverWait(current_driver, 20).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            break
        except (TimeoutException, InvalidSessionIdException) as e:
            print(f"Attempt {attempt + 1}/{retries} failed for {course_url}: {e}")
            if attempt + 1 == retries:
                print(f"Max retries reached for {course_url}. Skipping.")
                return {}, current_driver
            current_driver.quit()
            new_driver = initialize_driver()
            if not new_driver:
                print("Failed to reinitialize WebDriver. Skipping.")
                return {}, current_driver
            current_driver = new_driver
            time.sleep(5)
        except Exception as e:
            print(f"Unexpected error loading {course_url}: {e}")
            return {}, current_driver

    # Determine course level
    if course_type == 'undergraduate':
        course_level = 'Undergraduate'
    elif course_type in ['graduate', 'kennedy', 'education', 'medical', 'seas', 'business', 'law']:
        course_level = 'Postgraduate'
    else:
        course_level = 'Continuing Education (UG/PG)'

    data = {
        'Country': 'United States',
        'University': 'Harvard University',
        'Course Level': course_level,
        'QS UNIVERSITY RANKING': '4',
        'Course URL': course_url
    }

    try:
        # Course Name with BA/MA
        try:
            title = current_driver.find_element(By.CSS_SELECTOR, "h1, .page-title, .program-title, .title, .program-name, .hero-title").text.strip()
            # Append BA/MA unless degree is already specified (e.g., MBA, JD)
            if title and title != 'N/A':
                if course_level == 'Undergraduate' and not any(x in title for x in ['BA', 'BS', 'Bachelor']):
                    title = f"{title}, BA"
                elif course_level == 'Postgraduate' and not any(x in title for x in ['MA', 'MS', 'MBA', 'JD', 'Master', 'PhD']):
                    title = f"{title}, MA"
            data['Course Name'] = title if title else 'N/A'
        except NoSuchElementException:
            data['Course Name'] = 'N/A'

        # Discipline
        discipline = title.split(',')[0].split()[0] if title != 'N/A' and title.split(',')[0].split() else 'N/A'
        data['Discipline'] = discipline

        # Area of Study
        area_of_study = (
            'Science' if any(x in title.lower() for x in ['physics', 'chemistry', 'engineering', 'biology', 'medicine', 'biotechnology', 'informatics', 'computer science', 'mathematics', 'statistics'])
            else 'Humanities' if any(x in title.lower() for x in ['history', 'literature', 'philosophy', 'english', 'art', 'writing', 'religion', 'languages'])
            else 'Social Sciences' if any(x in title.lower() for x in ['economics', 'politics', 'sociology', 'psychology', 'anthropology', 'government'])
            else 'Education' if any(x in title.lower() for x in ['education', 'teaching'])
            else 'Business & Management' if any(x in title.lower() for x in ['business', 'management', 'finance', 'administration', 'mba'])
            else 'Law' if any(x in title.lower() for x in ['law', 'legal', 'juris'])
            else 'Other'
        )
        data['Area of Study'] = area_of_study

        # Overview
        try:
            overview_elements = current_driver.find_elements(By.CSS_SELECTOR, ".program-overview, .description, .content, div[class*='overview'], p, .intro, .summary, .program-description")
            overview = ' '.join([el.text.strip() for el in overview_elements if el.text.strip()])[:500]
            data['OVERVIEW'] = overview if overview else 'N/A'
        except:
            data['OVERVIEW'] = 'N/A'
        if data['OVERVIEW'] == 'N/A' or len(data['OVERVIEW']) < 50:
            data['OVERVIEW'] = generate_course_content(data['Course Name'], course_level, discipline, area_of_study, 'OVERVIEW')

        # Intakes
        try:
            intakes = current_driver.find_element(By.XPATH, "//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'intake') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'start date') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'term')]").text.strip()
            data['INTAKES'] = intakes[:100] if intakes else 'N/A'
        except NoSuchElementException:
            data['INTAKES'] = generate_course_content(data['Course Name'], course_level, discipline, area_of_study, 'INTAKES')

        # Course Duration
        try:
            duration = current_driver.find_element(By.XPATH, "//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'duration') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'length') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'years')]").text.strip()
            data['Course Duration'] = duration[:100] if duration else 'N/A'
        except NoSuchElementException:
            data['Course Duration'] = generate_course_content(data['Course Name'], course_level, discipline, area_of_study, 'Course Duration')

        # Application Deadline
        try:
            deadline = current_driver.find_element(By.XPATH, "//*[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'deadline') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'application')]").text.strip()
            data['APPLICATION DEADLINE'] = deadline[:100] if deadline else 'N/A'
        except NoSuchElementException:
            data['APPLICATION DEADLINE'] = generate_course_content(data['Course Name'], course_level, discipline, area_of_study, 'APPLICATION DEADLINE')

        # Eligibility Requirement
        try:
            eligibility = current_driver.find_element(By.CSS_SELECTOR, ".requirements, div[class*='requirements'], div[class*='admission'], .eligibility, .admissions-criteria").text.strip()
            if 'TOEFL' not in eligibility and 'IELTS' not in eligibility:
                eligibility += " Indian students: CBSE/ISC or equivalent with 85%+ aggregate."
            data['ELIGIBILITY REQUIREMENT'] = eligibility[:500] if eligibility else 'N/A'
        except NoSuchElementException:
            data['ELIGIBILITY REQUIREMENT'] = (
                'High school diploma or equivalent (CBSE/ISC 85%+), SAT/ACT, TOEFL iBT 100 or IELTS 7.0' if course_level == 'Undergraduate' else
                'Bachelor’s degree (First Class or 3.5/4.0 GPA), GRE/GMAT/LSAT (if required), TOEFL iBT 100 or IELTS 7.0'
            )

        # Tuition Fee
        try:
            fee = current_driver.find_element(By.CSS_SELECTOR, ".fees, div[class*='tuition'], div[class*='cost'], .cost, .tuition-fees").text.strip()
            data['TUITION FEE'] = fee[:100] if fee else 'N/A'
        except NoSuchElementException:
            data['TUITION FEE'] = (
                '$61,768/year (2025-26, International)' if course_level == 'Undergraduate' else
                '$30,000-$70,000/year (varies)'
            )

        # Test Requirements
        try:
            tests = current_driver.find_element(By.CSS_SELECTOR, ".tests, div[class*='admissions-test'], .test-requirements, .standardized-tests").text.strip()
            data['TEST REQUIREMENTS'] = tests[:100] if tests else 'N/A'
        except NoSuchElementException:
            data['TEST REQUIREMENTS'] = (
                'SAT or ACT, TOEFL iBT or IELTS' if course_level == 'Undergraduate' else
                'GRE, GMAT, or LSAT (if required), TOEFL iBT or IELTS'
            )

        # Overall Required Score
        try:
            score = current_driver.find_element(By.CSS_SELECTOR, ".requirements, div[class*='requirements'], .gpa, .academic-criteria").text.strip()
            data['OVERALL REQUIRED SCORE'] = score[:100] if score else 'N/A'
        except NoSuchElementException:
            data['OVERALL REQUIRED SCORE'] = generate_course_content(data['Course Name'], course_level, discipline, area_of_study, 'OVERALL REQUIRED SCORE')

        # Application Requirements
        try:
            app_req = current_driver.find_element(By.CSS_SELECTOR, ".application, div[class*='application'], .admissions, .application-process").text.strip()
            data['APPLICATION REQUIREMENTS'] = app_req[:500] if app_req else 'N/A'
        except NoSuchElementException:
            data['APPLICATION REQUIREMENTS'] = (
                'Common App/Coalition App, essays, 2-3 letters of recommendation, transcripts, TOEFL/IELTS, $85 fee' if course_level == 'Undergraduate' else
                'Online application, CV, statement of purpose, 3 letters of recommendation, transcripts, TOEFL/IELTS, $105-$150 fee'
            )

        # Job Role Guaranteed
        data['JOB ROLE GUARANTEED'] = generate_course_content(data['Course Name'], course_level, discipline, area_of_study, 'JOB ROLE GUARANTEED')

        # Top Recruiters
        try:
            recruiters = current_driver.find_element(By.CSS_SELECTOR, ".career, div[class*='career'], .placement, .recruiters").text.strip()
            data['TOP RECRUITERS'] = recruiters[:500] if recruiters else 'N/A'
        except NoSuchElementException:
            data['TOP RECRUITERS'] = generate_course_content(data['Course Name'], course_level, discipline, area_of_study, 'TOP RECRUITERS')

        # Scholarships
        try:
            scholarships = current_driver.find_element(By.CSS_SELECTOR, ".scholarships, div[class*='financial-aid'], .funding, .scholarship-info").text.strip()
            data['SCHOLARSHIPS'] = scholarships[:500] if scholarships else 'N/A'
        except NoSuchElementException:
            data['SCHOLARSHIPS'] = generate_course_content(data['Course Name'], course_level, discipline, area_of_study, 'SCHOLARSHIPS')

        # Type of Scholarship
        data['Type of Scholarship'] = 'Need-based, Merit-based' if 'scholarships' in data['SCHOLARSHIPS'].lower() else 'N/A'

        # Other Funding
        data['Other Funding'] = 'Work-study, external grants' if course_level in ['Undergraduate', 'Postgraduate'] else 'N/A'

    except Exception as e:
        print(f"Error scraping {course_url}: {e}")

    return data, current_driver

def main():
    """Main function to scrape Harvard University courses and save to CSV."""
    global driver
    # Get course links
    ug_links, driver = get_course_links(UG_URL, 'undergraduate', driver)
    pg_links, driver = get_course_links(PG_URL, 'graduate', driver)
    additional_links = []
    for course_type, url in SCHOOL_URLS:
        school_links, driver = get_course_links(url, course_type, driver)
        additional_links.extend(school_links)

    all_links = ug_links + pg_links + additional_links
    print(f"Found {len(all_links)} courses (UG: {len(ug_links)}, PG: {len(pg_links)}, Others: {len(additional_links)}).")

    # Scrape details
    data = []
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    for i, (link, course_type) in enumerate(all_links, 1):
        print(f"Scraping ({i}/{len(all_links)}) {course_type}: {link}...")
        course_data, driver = scrape_course_details(link, course_type, driver)
        if course_data:
            data.append(course_data)
        time.sleep(2)

    if not data:
        print("No data scraped. Check selectors or page source.")
        driver.quit()
        return

    # Create DataFrame with exact column order
    expected_columns = [
        'Country', 'Course Name', 'Course Level', 'University', 'QS UNIVERSITY RANKING',
        'OVERVIEW', 'INTAKES', 'Course Duration', 'APPLICATION DEADLINE', 'ELIGIBILITY REQUIREMENT',
        'TUITION FEE', 'TEST REQUIREMENTS', 'Discipline', 'Area of Study', 'OVERALL REQUIRED SCORE',
        'APPLICATION REQUIREMENTS', 'JOB ROLE GUARANTEED', 'TOP RECRUITERS', 'SCHOLARSHIPS',
        'Type of Scholarship', 'Other Funding'
    ]
    df = pd.DataFrame(data)
    for col in expected_columns:
        if col not in df.columns:
            df[col] = 'N/A'
    df = df[expected_columns]

    # Load existing CSV and merge
    final_file = os.path.join(OUTPUT_DIR, 'harvard_courses.csv')
    if os.path.exists(final_file):
        try:
            existing_df = pd.read_csv(final_file)
            for col in expected_columns:
                if col not in existing_df.columns:
                    existing_df[col] = 'N/A'
            existing_df = existing_df[expected_columns]
            combined_df = pd.concat([existing_df, df], ignore_index=True)
            combined_df = combined_df.drop_duplicates(subset=['Course Name', 'Course Level', 'University'], keep='last')
        except Exception as e:
            print(f"Error merging with existing CSV: {e}")
            combined_df = df
    else:
        combined_df = df

    # Save to CSV
    try:
        combined_df.to_csv(final_file, index=False)
        print(f"\nFinal data saved to {final_file}")
        print("\nDataFrame Preview:")
        print(combined_df.head())
    except PermissionError as e:
        print(f"PermissionError: {e}. Ensure {final_file} is not open.")
        alt_final_file = os.path.join(OUTPUT_DIR, f'harvard_courses_alt_{timestamp}.csv')
        try:
            combined_df.to_csv(alt_final_file, index=False)
            print(f"Final data saved to {alt_final_file}")
        except Exception as e:
            print(f"Failed to save final CSV: {e}")

    driver.quit()

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Script failed: {e}")
        driver.quit()