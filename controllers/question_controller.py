from flask import request, jsonify
from extensions import mysql
import json
import pandas as pd
import io

def add_questions():
    data = request.get_json()
    room_id = data.get('room_id')
    questions = data.get('questions') # List of question objects

    if not room_id or not questions:
        return jsonify({"message": "Missing required fields"}), 400

    cur = mysql.connection.cursor()
    try:
        for q in questions:
            topic = q.get('topic')
            question_text = q.get('question_text')
            options = json.dumps(q.get('options'))
            correct_ans = q.get('correct_ans')
            image_url = q.get('image_url')

            cur.execute("""
                INSERT INTO questions (room_id, topic, question_text, options_json, correct_ans, image_url)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (room_id, topic, question_text, options, correct_ans, image_url))
        
        mysql.connection.commit()
        cur.close()
        return jsonify({"message": "Questions added successfully"}), 201
    except Exception as e:
        mysql.connection.rollback()
        cur.close()
        return jsonify({"message": str(e)}), 500

def get_questions(room_key):
    # Retrieve room_id first
    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM rooms WHERE room_key = %s", (room_key,))
    room = cur.fetchone()
    
    if not room:
        cur.close()
        return jsonify({"message": "Room not found"}), 404
        
    room_id = room['id']
    
    cur.execute("SELECT * FROM questions WHERE room_id = %s", (room_id,))
    questions = cur.fetchall()
    cur.close()
    
    # Parse options_json
    for q in questions:
        if isinstance(q.get('options_json'), str):
             q['options'] = json.loads(q['options_json'])
        else:
             q['options'] = q['options_json']
             
    type = request.args.get('type')
    if type != 'admin':
         for q in questions:
             q.pop('correct_ans', None)

    return jsonify(questions), 200

def parse_pdf(file):
    from pypdf import PdfReader
    import re
    
    reader = PdfReader(file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() + "\n"
    
    lines = text.split('\n')
    questions = []
    current_q = None
    
    # regex patterns
    q_pattern = re.compile(r'^(Q[:\.]?|Question\s*\d+[:\.]?|\d+[\.)])\s*(.*)', re.IGNORECASE)
    opt_pattern = re.compile(r'^([A-D]|[a-d])[\)\.]\s*(.*)')
    ans_key_pattern = re.compile(r'^(Answer\s*Key|Answers)[:\-]?\s*', re.IGNORECASE)
    ans_line_pattern = re.compile(r'(\d+)[\.:\s\-]+([A-D])', re.IGNORECASE)
    
    # Store all questions to map answers later if needed
    raw_questions = []
    
    # Helper to finalize question
    def finalize_q(q):
        if q:
            # Clean up options
            # If options are empty, maybe they are inline? (Not handling complex inline yet)
            raw_questions.append(q)

    in_answer_key_section = False
    answer_key_map = {}

    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Check for Answer Key Section at bottom
        if ans_key_pattern.match(line):
            in_answer_key_section = True
            finalize_q(current_q)
            current_q = None
            continue
            
        if in_answer_key_section:
            # Parse lines like "1. A 2. B" or "1-A, 2-B"
            # Find all matches in the line
            matches = ans_line_pattern.findall(line)
            for num, opt in matches:
                answer_key_map[str(num)] = opt.upper()
            continue
            
        # Normal Parsing
        # Detect Question
        q_match = q_pattern.match(line)
        if q_match:
            finalize_q(current_q)
            
            # Extract question number if possible for mapping
            q_num = None
            prefix = q_match.group(1) # e.g. "1." or "Q:"
            if prefix[0].isdigit():
                q_num = re.match(r'\d+', prefix).group(0)
            
            q_text = q_match.group(2).strip()
            
            # Check for inline options in question text
            # Pattern: (a) Option A (b) Option B ...
            
            # Pre-process to handle noise and correct answer markers
            # Look for markers like *o(c) or *(c) or just (c)
            # We want to identify the correct answer if a '*' is present near a marker
            
            # Helper to find if a specific option letter is marked as correct in the text
            correct_inline_char = None
            
            # Regex to find marked options e.g. * (c) or *o(c) or *c)
            # Capture the letter
            mark_match = re.search(r'[\*√][\s\'\"o]*\(?([a-d])[\)\.]', q_text, re.IGNORECASE)
            if mark_match:
                correct_inline_char = mark_match.group(1).lower()
                
            # Normalize markers for splitting
            # Replace *o(c), "(d), etc. with simple (c), (d) but keep spaces
            # We replace them with a standard delimiter to split easily
            # But we must be careful not to destroy text. 
            # Strategy: Regex split by "loosely matching marker"
            
            # This regex attempts to find (a) (b) (c) (d) with prefixes/suffixes noise
            # It captures the LETTER inside
            split_pattern = r'(?:[\s,\.\'\"o\*√]+)\(?([a-d])\)[\.\s]+' 
            # Interpreting the user's noise: *o(c) -> *o is prefix, (c) is marker. 
            # Also user has "'(d) -> "' prefix.
            
            # Let's try a more aggressive split that looks for the PAREN structure specifically
            # (\([a-d]\)) is standard. User has *o(c).
            # We will use re.split capturing the delimiter.
            
            # Improved Split Regex:
            # Look for: non-word chars (space, punctuation) followed by (char)
            # We capture the char to identify which option it is.
            tokens = re.split(r'(?:^|[\s\.\'\"o\*√]+)\(?([a-d])\)[\.\s]+', q_text, flags=re.IGNORECASE)
            
            found_options = []
            q_text_clean = q_text # Default
            found_correct_ans = None
            
            if len(tokens) > 2:
                # tokens[0] = Question Text
                # tokens[1] = First Marker Letter (e.g. 'a')
                # tokens[2] = Content for 'a'
                # tokens[3] = Second Marker Letter (e.g. 'b')
                # tokens[4] = Content for 'b'
                
                q_text_clean = tokens[0].strip()
                
                # Check if we successfully split at least 2 options
                # Parsing
                for i in range(1, len(tokens), 2):
                    if i+1 < len(tokens):
                        opt_char = tokens[i].lower()
                        opt_val = tokens[i+1].strip()
                        found_options.append(opt_val)
                        
                        # If we identified this char as correct earlier via regex
                        if correct_inline_char and opt_char == correct_inline_char:
                             found_correct_ans = opt_val
            
            current_q = {
                "number": q_num, # Temp field for mapping
                "topic": "General",
                "question_text": q_text_clean,
                "options": found_options,
                "correct_ans": found_correct_ans,
                "image_url": None
            }
            
            # If we detected correct answer inline, set it
            if correct_inline_char and found_options:
                 # Find the option string that corresponds to the correct char
                 # mapped by index a->0, b->1...
                 idx = ord(correct_inline_char) - ord('a')
                 if idx < len(found_options):
                     current_q['correct_ans'] = found_options[idx]
            
            continue
        
        # Detect Options (Multiline)
        # Check for special markers like * or √
        is_correct = False
        clean_line = line
        if line.startswith('*') or line.startswith('√'):
            is_correct = True
            clean_line = line[1:].strip()
            
        opt_match = opt_pattern.match(clean_line)
        if current_q and opt_match:
            # If we already found inline options, we might be mixing formats or refining
            # But usually it's one or the other. If inline options existed, appending might be wrong unless mixed.
            # For now, append.
            
            opt_char = opt_match.group(1).upper()
            opt_text = opt_match.group(2).strip()
            
            current_q['options'].append(opt_text)
            
            if is_correct:
                current_q['correct_ans'] = opt_text
            
            continue
            
        # Detect Inline Answer line (e.g. "Ans: B")
        if current_q and line.lower().startswith(('ans:', 'answer:', 'correct:')):
            parts = line.split(':', 1)
            ans_text = parts[1].strip()
            # If it's a letter
            if len(ans_text) == 1 and ans_text.lower() in ['a', 'b', 'c', 'd']:
                idx = ord(ans_text.lower()) - ord('a')
                if idx < len(current_q['options']):
                    current_q['correct_ans'] = current_q['options'][idx]
            else:
                 current_q['correct_ans'] = ans_text
            continue

        # Append to question text if not an option and we are in a question
        if current_q and len(current_q['options']) < 4: 
             # Only append to q_text if separate options haven't started yet
             # But wait, if inline options were found, len(options) > 0.
             # So if options are already found (inline), we shouldn't append blindly unless it's multiline logic
             # This is tricky. Let's assume if options found, subsequent lines are next question or something else
             if len(current_q['options']) == 0:
                  current_q['question_text'] += " " + line

    finalize_q(current_q)
    
    # Post-processing: Map Answer Key if exists
    if answer_key_map:
        for i, q in enumerate(raw_questions):
            # Try to map by number
            q_num = q.get('number')
            if q_num and q_num in answer_key_map:
                ans_char = answer_key_map[q_num]
                # Map char to option text
                idx = ord(ans_char) - ord('A')
                if idx < len(q['options']):
                    q['correct_ans'] = q['options'][idx]
            # Fallback: if no number but sequential, maybe map by index i+1?
            elif str(i+1) in answer_key_map and not q.get('correct_ans'):
                 ans_char = answer_key_map[str(i+1)]
                 idx = ord(ans_char) - ord('A')
                 if idx < len(q['options']):
                    q['correct_ans'] = q['options'][idx]

    # Clean up temp fields
    final_questions = []
    for q in raw_questions:
        if q.get('correct_ans'): # Only add if we resolved an answer
            q.pop('number', None)
            final_questions.append(q)
            
    return pd.DataFrame(final_questions)

def upload_questions():
    if 'file' not in request.files:
        return jsonify({"message": "No file part"}), 400
    
    file = request.files['file']
    room_id = request.form.get('room_id')
    
    if file.filename == '':
        return jsonify({"message": "No selected file"}), 400
        
    if not room_id:
        return jsonify({"message": "Room ID missing"}), 400

    try:
        if file.filename.endswith('.csv') or file.filename.endswith('.txt'):
            df = pd.read_csv(file)
        elif file.filename.endswith('.xlsx') or file.filename.endswith('.xls'):
            df = pd.read_excel(file)
        elif file.filename.endswith('.pdf'):
            df = parse_pdf(file)
        else:
            return jsonify({"message": "Invalid file format. Use CSV, Excel, or PDF."}), 400
            
        # If PDF already parsed to records, convert to standard struct if needed
        # but parse_pdf returns DF with correct columns already roughly
        
        # Normalize columns
        df.columns = [c.lower().replace(' ', '_') for c in df.columns]
        
        questions_to_add = []
        for index, row in df.iterrows():
            # Basic validation
            if pd.isna(row.get('question_text')) or pd.isna(row.get('correct_ans')):
                continue
            
            # PDF parser returns list of options, CSV/Excel might have separate columns
            options = []
            if 'options' in row: # From PDF
                 options = row['options']
                 # Ensure 4 options via padding if needed
                 while len(options) < 4:
                     options.append("-")
            else: # From CSV/Excel
                options = [
                    str(row.get('option_a', '')),
                    str(row.get('option_b', '')),
                    str(row.get('option_c', '')),
                    str(row.get('option_d', ''))
                ]
            
            questions_to_add.append({
                "topic": row.get('topic', 'General'),
                "question_text": row.get('question_text'),
                "options": options,
                "correct_ans": str(row.get('correct_ans')),
                "image_url": None
            })
            
        if not questions_to_add:
             return jsonify({"message": "No valid questions found in file"}), 400
             
        # Reuse logic
        cur = mysql.connection.cursor()
        for q in questions_to_add:
            cur.execute("""
                INSERT INTO questions (room_id, topic, question_text, options_json, correct_ans, image_url)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (room_id, q['topic'], q['question_text'], json.dumps(q['options']), q['correct_ans'], q['image_url']))
            
        mysql.connection.commit()
        cur.close()
        
        return jsonify({"message": f"Successfully uploaded {len(questions_to_add)} questions"}), 201

    except Exception as e:
        return jsonify({"message": f"Error processing file: {str(e)}"}), 500
