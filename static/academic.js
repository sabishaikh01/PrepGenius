const catalog = JSON.parse(document.querySelector('#academic-catalog').textContent);
const stream = document.querySelector('#academic-stream');
const degree = document.querySelector('#academic-degree');
const roles = document.querySelector('#placement-roles');
const degreeRoles = {
  "IT & Computer Science": {
    "MCA": [
      "Full Stack Developer",
      "Software Engineer (SDE)",
      "Data Analyst / AI Engineer",
      "Data Scientist",
      "Cloud Engineer",
      "QA Engineer",
      "DevOps Engineer",
      "Cybersecurity Analyst",
      "Mobile Developer",
      "Database Administrator"
    ],
    "B.Tech": [
      "Full Stack Developer",
      "Software Engineer (SDE)",
      "Data Analyst / AI Engineer",
      "Data Scientist",
      "Cloud Engineer",
      "QA Engineer",
      "DevOps Engineer",
      "Cybersecurity Analyst",
      "Mobile Developer",
      "Database Administrator"
    ],
    "B.E.": [
      "Full Stack Developer",
      "Software Engineer (SDE)",
      "Data Analyst / AI Engineer",
      "Data Scientist",
      "Cloud Engineer",
      "QA Engineer",
      "DevOps Engineer",
      "Cybersecurity Analyst",
      "Mobile Developer",
      "Database Administrator"
    ],
    "M.Tech": [
      "Full Stack Developer",
      "Software Engineer (SDE)",
      "Data Analyst / AI Engineer",
      "Data Scientist",
      "Cloud Engineer",
      "QA Engineer",
      "DevOps Engineer",
      "Cybersecurity Analyst",
      "Mobile Developer",
      "Database Administrator"
    ],
    "BCA": [
      "Full Stack Developer",
      "Software Engineer (SDE)",
      "QA Engineer",
      "Mobile Developer",
      "Database Administrator"
    ],
    "Diploma": [
      "Full Stack Developer",
      "Software Engineer (SDE)",
      "QA Engineer",
      "Mobile Developer",
      "Database Administrator"
    ],
    "B.Sc.": [
      "Full Stack Developer",
      "Data Analyst / AI Engineer",
      "QA Engineer",
      "Mobile Developer",
      "Database Administrator"
    ],
    "M.Sc.": [
      "Software Engineer (SDE)",
      "Data Analyst / AI Engineer",
      "Data Scientist",
      "Cybersecurity Analyst",
      "Database Administrator"
    ],
    "Ph.D.": [
      "Software Engineer (SDE)",
      "Data Analyst / AI Engineer",
      "Data Scientist",
      "Cybersecurity Analyst",
      "Database Administrator"
    ]
  },
  "Management & Commerce (MBA)": {
    "MBA": [
      "Financial Analyst",
      "Marketing & Brand Manager",
      "HR & Operations Manager",
      "Management Consultant",
      "Product Manager",
      "Business Analyst",
      "Supply Chain Analyst",
      "Sales Executive",
      "Talent Acquisition Specialist"
    ],
    "PGDM": [
      "Financial Analyst",
      "Marketing & Brand Manager",
      "HR & Operations Manager",
      "Management Consultant",
      "Product Manager",
      "Business Analyst",
      "Supply Chain Analyst",
      "Sales Executive",
      "Talent Acquisition Specialist"
    ],
    "BBA": [
      "Marketing & Brand Manager",
      "HR & Operations Manager",
      "Business Analyst",
      "Supply Chain Analyst",
      "Sales Executive",
      "Talent Acquisition Specialist"
    ],
    "BMS": [
      "Marketing & Brand Manager",
      "HR & Operations Manager",
      "Business Analyst",
      "Supply Chain Analyst",
      "Sales Executive",
      "Talent Acquisition Specialist"
    ],
    "B.Com": [
      "Financial Analyst",
      "Business Analyst",
      "Accountant",
      "Investment Analyst",
      "Sales Executive"
    ],
    "M.Com": [
      "Financial Analyst",
      "Business Analyst",
      "Accountant",
      "Investment Analyst"
    ],
    "Ph.D.": [
      "Financial Analyst",
      "Management Consultant",
      "Business Analyst",
      "Investment Analyst"
    ]
  },
  "Core Engineering & Technology": {
    "B.Tech": [
      "Mechanical Engineer",
      "Civil Engineer",
      "Electrical Engineer",
      "Electronics Engineer",
      "Chemical Engineer",
      "Aerospace Engineer",
      "Industrial Engineer",
      "Quality Engineer",
      "Robotics Engineer"
    ],
    "B.E.": [
      "Mechanical Engineer",
      "Civil Engineer",
      "Electrical Engineer",
      "Electronics Engineer",
      "Chemical Engineer",
      "Aerospace Engineer",
      "Industrial Engineer",
      "Quality Engineer",
      "Robotics Engineer"
    ],
    "M.Tech": [
      "Mechanical Engineer",
      "Civil Engineer",
      "Electrical Engineer",
      "Electronics Engineer",
      "Chemical Engineer",
      "Aerospace Engineer",
      "Industrial Engineer",
      "Quality Engineer",
      "Robotics Engineer"
    ],
    "M.E.": [
      "Mechanical Engineer",
      "Civil Engineer",
      "Electrical Engineer",
      "Electronics Engineer",
      "Chemical Engineer",
      "Aerospace Engineer",
      "Industrial Engineer",
      "Quality Engineer",
      "Robotics Engineer"
    ],
    "Diploma": [
      "Mechanical Engineer",
      "Civil Engineer",
      "Electrical Engineer",
      "Electronics Engineer",
      "Quality Engineer"
    ],
    "Ph.D.": [
      "Electronics Engineer",
      "Chemical Engineer",
      "Aerospace Engineer",
      "Industrial Engineer",
      "Robotics Engineer"
    ]
  },
  "Natural Sciences & Mathematics": {
    "B.Sc.": [
      "Research Associate",
      "Laboratory Analyst",
      "Actuarial Analyst"
    ],
    "BS": [
      "Research Associate",
      "Laboratory Analyst",
      "Actuarial Analyst"
    ],
    "M.Sc.": [
      "Research Associate",
      "Statistician",
      "Laboratory Analyst",
      "Biotechnologist",
      "Environmental Scientist",
      "Actuarial Analyst"
    ],
    "MS": [
      "Research Associate",
      "Statistician",
      "Laboratory Analyst",
      "Biotechnologist",
      "Environmental Scientist",
      "Actuarial Analyst"
    ],
    "Ph.D.": [
      "Research Associate",
      "Statistician",
      "Biotechnologist",
      "Environmental Scientist"
    ]
  },
  "Medicine & Allied Health": {
    "MBBS": [
      "Clinical Research Associate",
      "Medical Officer",
      "Public Health Analyst"
    ],
    "MD": [
      "Clinical Research Associate",
      "Medical Officer",
      "Public Health Analyst"
    ],
    "MS": [
      "Clinical Research Associate",
      "Medical Officer",
      "Public Health Analyst"
    ],
    "BDS": [
      "Dentist",
      "Clinical Research Associate"
    ],
    "B.Sc.": [
      "Clinical Research Associate",
      "Nurse",
      "Public Health Analyst"
    ],
    "M.Sc.": [
      "Clinical Research Associate",
      "Nurse",
      "Public Health Analyst"
    ],
    "BPT": [
      "Physiotherapist",
      "Clinical Research Associate"
    ],
    "MPT": [
      "Physiotherapist",
      "Clinical Research Associate"
    ],
    "B.Pharm": [
      "Pharmacist",
      "Clinical Research Associate"
    ],
    "M.Pharm": [
      "Pharmacist",
      "Clinical Research Associate"
    ],
    "Pharm.D.": [
      "Pharmacist",
      "Clinical Research Associate"
    ],
    "MPH": [
      "Public Health Analyst",
      "Clinical Research Associate"
    ],
    "BAMS": [
      "Clinical Research Associate",
      "Public Health Analyst"
    ],
    "BHMS": [
      "Clinical Research Associate",
      "Public Health Analyst"
    ],
    "Ph.D.": [
      "Clinical Research Associate",
      "Public Health Analyst"
    ]
  },
  "Arts, Humanities & Social Sciences": {
    "BA": [
      "Research Assistant",
      "Content Writer",
      "Translator",
      "Community Coordinator"
    ],
    "MA": [
      "Policy Analyst",
      "Research Assistant",
      "Content Writer",
      "Translator"
    ],
    "BSW": [
      "Social Worker",
      "Research Assistant",
      "Community Coordinator"
    ],
    "MSW": [
      "Social Worker",
      "Research Assistant",
      "Community Coordinator"
    ],
    "Ph.D.": [
      "Policy Analyst",
      "Research Assistant"
    ]
  },
  "Law & Public Policy": {
    "LL.B.": [
      "Legal Associate",
      "Compliance Analyst",
      "Policy Researcher",
      "Contracts Analyst"
    ],
    "BA LL.B.": [
      "Legal Associate",
      "Compliance Analyst",
      "Policy Researcher",
      "Contracts Analyst"
    ],
    "LL.M.": [
      "Legal Associate",
      "Compliance Analyst",
      "Policy Researcher",
      "Contracts Analyst"
    ],
    "BBA LL.B.": [
      "Legal Associate",
      "Compliance Analyst",
      "Contracts Analyst"
    ],
    "MPP": [
      "Compliance Analyst",
      "Policy Researcher"
    ],
    "Ph.D.": [
      "Compliance Analyst",
      "Policy Researcher"
    ]
  },
  "Design, Media & Communication": {
    "B.Des.": [
      "UX Designer",
      "Graphic Designer",
      "Visual Designer",
      "Animator"
    ],
    "M.Des.": [
      "UX Designer",
      "Graphic Designer",
      "Visual Designer",
      "Animator"
    ],
    "BFA": [
      "Graphic Designer",
      "Visual Designer",
      "Animator"
    ],
    "MFA": [
      "Graphic Designer",
      "Visual Designer",
      "Animator"
    ],
    "BA": [
      "Journalist",
      "Video Editor",
      "Public Relations Executive"
    ],
    "MA": [
      "Journalist",
      "Video Editor",
      "Public Relations Executive"
    ],
    "BJMC": [
      "Journalist",
      "Video Editor",
      "Public Relations Executive"
    ],
    "MJMC": [
      "Journalist",
      "Video Editor",
      "Public Relations Executive"
    ],
    "Diploma": [
      "Graphic Designer",
      "Visual Designer",
      "Animator",
      "Video Editor"
    ]
  },
  "Architecture & Planning": {
    "B.Arch.": [
      "Architect",
      "BIM Coordinator",
      "Landscape Designer"
    ],
    "M.Arch.": [
      "Architect",
      "BIM Coordinator",
      "Landscape Designer"
    ],
    "B.Plan.": [
      "Urban Planner",
      "Landscape Designer"
    ],
    "M.Plan.": [
      "Urban Planner",
      "Landscape Designer"
    ],
    "Diploma": [
      "BIM Coordinator"
    ],
    "Ph.D.": [
      "Urban Planner",
      "Landscape Designer"
    ]
  },
  "Education & Training": {
    "B.Ed.": [
      "Teacher",
      "Academic Coordinator"
    ],
    "D.El.Ed.": [
      "Teacher",
      "Academic Coordinator"
    ],
    "M.Ed.": [
      "Teacher",
      "Instructional Designer",
      "Academic Coordinator",
      "Learning Designer"
    ],
    "BA": [
      "Instructional Designer",
      "Academic Coordinator",
      "Learning Designer"
    ],
    "MA": [
      "Instructional Designer",
      "Academic Coordinator",
      "Learning Designer"
    ],
    "Ph.D.": [
      "Instructional Designer",
      "Academic Coordinator",
      "Learning Designer"
    ]
  },
  "Agriculture & Food Sciences": {
    "B.Sc.": [
      "Agronomist",
      "Food Technologist",
      "Agricultural Officer",
      "Food Quality Analyst"
    ],
    "M.Sc.": [
      "Agronomist",
      "Food Technologist",
      "Agricultural Officer",
      "Food Quality Analyst"
    ],
    "B.Tech": [
      "Food Technologist",
      "Food Quality Analyst"
    ],
    "M.Tech": [
      "Food Technologist",
      "Food Quality Analyst"
    ],
    "B.V.Sc.": [
      "Agricultural Officer"
    ],
    "Ph.D.": [
      "Agronomist",
      "Food Technologist",
      "Food Quality Analyst"
    ]
  },
  "Hospitality, Tourism & Aviation": {
    "BHM": [
      "Hotel Operations Associate",
      "Travel Consultant",
      "Event Coordinator"
    ],
    "B.Sc.": [
      "Hotel Operations Associate",
      "Travel Consultant",
      "Event Coordinator",
      "Airline Operations Executive"
    ],
    "BA": [
      "Hotel Operations Associate",
      "Travel Consultant",
      "Event Coordinator",
      "Airline Operations Executive"
    ],
    "BBA": [
      "Hotel Operations Associate",
      "Event Coordinator",
      "Airline Operations Executive"
    ],
    "MBA": [
      "Hotel Operations Associate",
      "Event Coordinator",
      "Airline Operations Executive"
    ],
    "Diploma": [
      "Hotel Operations Associate",
      "Travel Consultant",
      "Event Coordinator"
    ]
  },
  "Interdisciplinary & Vocational Studies": {
    "BA": [
      "Project Coordinator",
      "Operations Associate",
      "Program Associate"
    ],
    "B.Sc.": [
      "Project Coordinator",
      "Operations Associate",
      "Field Technician",
      "Program Associate"
    ],
    "B.Voc.": [
      "Project Coordinator",
      "Operations Associate",
      "Field Technician",
      "Program Associate"
    ],
    "M.Voc.": [
      "Project Coordinator",
      "Operations Associate",
      "Field Technician",
      "Program Associate"
    ],
    "Diploma": [
      "Operations Associate",
      "Field Technician"
    ],
    "PG Diploma": [
      "Project Coordinator",
      "Operations Associate",
      "Program Associate"
    ],
    "Ph.D.": [
      "Project Coordinator",
      "Program Associate"
    ]
  }
};

const input = document.querySelector('#academic-role');
const list = document.createElement('div');
list.id = roles.id;
list.className = 'role-suggestions';
list.setAttribute('role', 'listbox');
list.setAttribute('aria-label', 'Suggested placement roles');
list.hidden = true;
input.removeAttribute('list');
input.autocomplete = 'off';
input.setAttribute('role', 'combobox');
input.setAttribute('aria-controls', list.id);
input.setAttribute('aria-autocomplete', 'list');
input.setAttribute('aria-expanded', 'false');
roles.replaceWith(list);

let active = -1;
function closeRoles() {
    active = -1;
    list.hidden = true;
    input.setAttribute('aria-expanded', 'false');
    input.removeAttribute('aria-activedescendant');
}

function showRoles(query = '') {
    const matches = suggestedRoles().filter(role => role.toLowerCase().includes(query.trim().toLowerCase()));
    closeRoles();
    list.replaceChildren(...matches.map((role, index) => {
        const option = document.createElement('div');
        option.id = 'placement-option-' + index;
        option.setAttribute('role', 'option');
        option.setAttribute('aria-selected', 'false');
        option.textContent = role;
        return option;
    }));
    if (matches.length) {
        list.hidden = false;
        list.scrollTop = 0;
        input.setAttribute('aria-expanded', 'true');
    }
}

function choose(option) {
    input.value = option.textContent;
    input.dispatchEvent(new Event('change', {bubbles: true}));
    closeRoles();
}

input.addEventListener('focus', () => showRoles());
input.addEventListener('click', () => { if (list.hidden) showRoles(); });
input.addEventListener('input', () => showRoles(input.value));
input.addEventListener('blur', closeRoles);
list.addEventListener('mousedown', event => event.preventDefault());
list.addEventListener('click', event => {
    const option = event.target.closest('[role="option"]');
    if (option) choose(option);
});
input.addEventListener('keydown', event => {
    if (event.isComposing) return;
    if (event.key === 'Escape' && !list.hidden) {
        event.preventDefault();
        closeRoles();
    } else if (event.key === 'Enter' && active >= 0) {
        event.preventDefault();
        choose(list.children[active]);
    } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        if (list.hidden) showRoles();
        if (!list.children.length) return;
        if (active >= 0) list.children[active].setAttribute('aria-selected', 'false');
        const last = list.children.length - 1;
        active = event.key === 'ArrowDown' ? Math.min(active + 1, last) : (active < 0 ? last : Math.max(active - 1, 0));
        const option = list.children[active];
        option.setAttribute('aria-selected', 'true');
        input.setAttribute('aria-activedescendant', option.id);
        const offset = option.getBoundingClientRect().top - list.getBoundingClientRect().top;
        if (offset < 0) list.scrollTop += offset;
        else if (offset + option.offsetHeight > list.clientHeight) list.scrollTop += offset + option.offsetHeight - list.clientHeight;
    }
});

function suggestedRoles() {
    return degreeRoles[stream.value]?.[degree.value] || [];
}

function updateRoleField(changed) {
    const available = suggestedRoles();
    if (changed && !available.includes(input.value)) input.value = '';
    input.disabled = !degree.value;
    input.placeholder = degree.value ? 'Search suggested roles or enter your own' : 'Choose your degree first';
    list.replaceChildren();
    closeRoles();
}

degree.addEventListener('change', () => updateRoleField(true));
updateRoleField(false);

stream.addEventListener('change', () => {
    const previous = degree.value;
    const available = catalog[stream.value]?.degrees || [];
    degree.replaceChildren(new Option('Choose a degree for your stream', ''),
        ...available.map(value => new Option(value, value)));
    degree.value = available.includes(previous) ? previous : '';
    updateRoleField(true);
});
