"""Static fixture data for the `seed_demo` management command.

Kept separate from the command itself so the command stays readable and
the data can be reviewed or extended without touching any logic. The
leading underscore keeps Django from picking this module up as a command.

Tier prices and delivery times are derived from each offer's base values
by `TIER_FACTORS`, so only one price per offer needs to be maintained.
"""

# (username, first_name, last_name, location, tel, working_hours, tagline)
BUSINESSES = [
    (
        'webcraft_studio', 'Lena', 'Hartmann', 'Hamburg',
        '+49 40 1234567', '9-17',
        'Frontend and full stack web development with a focus on '
        'accessible, fast interfaces.',
    ),
    (
        'pixel_forge', 'Tobias', 'Kern', 'Leipzig',
        '+49 341 9876543', '10-18',
        'Logo design, brand identities and print-ready artwork for '
        'small businesses.',
    ),
    (
        'datalys', 'Sarah', 'Winkler', 'Munich',
        '+49 89 4455667', '8-16',
        'Data analysis, dashboards and reporting pipelines for '
        'decision makers.',
    ),
    (
        'motionlab', 'David', 'Ferreira', 'Cologne',
        '+49 221 3344556', '11-19',
        'Video editing, motion graphics and animated explainers.',
    ),
    (
        'appwerk', 'Miriam', 'Sanchez', 'Berlin',
        '+49 30 7788990', '9-18',
        'Cross-platform mobile apps from prototype to store release.',
    ),
    (
        'seo_atelier', 'Jonas', 'Brandt', 'Stuttgart',
        '+49 711 2233445', '9-17',
        'Technical SEO audits, content strategy and search visibility.',
    ),
]

# (username, first_name, last_name, location, tel)
CUSTOMERS = [
    ('nordlicht_gmbh', 'Anna', 'Petrova', 'Kiel', '+49 431 1122334'),
    ('cafe_moringa', 'Mehmet', 'Yildiz', 'Bremen', '+49 421 5566778'),
    ('studio_lumen', 'Clara', 'Beck', 'Dresden', '+49 351 9900112'),
    ('bikeworks', 'Felix', 'Adler', 'Nuremberg', '+49 911 3344557'),
]

# business_username -> [(title, description, base_price, base_days), ...]
OFFERS = {
    'webcraft_studio': [
        (
            'Responsive company website',
            'A hand-built, mobile-first website tailored to your brand, '
            'including contact form and legal pages.',
            480, 10,
        ),
        (
            'Web app frontend in Angular',
            'Component-driven Angular frontend wired to your existing '
            'REST API, with routing and state handling.',
            890, 14,
        ),
    ],
    'pixel_forge': [
        (
            'Logo design with brand guide',
            'A distinctive logo delivered as vector files, plus a short '
            'guide covering colours, type and spacing.',
            260, 7,
        ),
        (
            'Print package for small business',
            'Business cards, letterhead and a folded flyer, all set up '
            'print-ready with bleed and colour profiles.',
            340, 9,
        ),
    ],
    'datalys': [
        (
            'Interactive sales dashboard',
            'Your sales data turned into a filterable dashboard with '
            'the metrics your team actually reviews.',
            620, 12,
        ),
        (
            'Data cleanup and reporting setup',
            'Messy exports normalised into a reliable dataset, plus a '
            'repeatable monthly reporting routine.',
            410, 8,
        ),
    ],
    'motionlab': [
        (
            'Animated explainer video',
            'A 60-second animated explainer including script polish, '
            'storyboard, voice-over sync and sound design.',
            750, 15,
        ),
        (
            'Social media video cutdowns',
            'Your long-form footage cut into vertical clips with '
            'subtitles, sized for each platform.',
            290, 6,
        ),
    ],
    'appwerk': [
        (
            'Mobile app MVP',
            'A working cross-platform app covering your core user '
            'journey, ready for testing with real users.',
            1450, 21,
        ),
        (
            'App store release support',
            'Store listings, screenshots, review checklist and the '
            'submission handled end to end.',
            380, 7,
        ),
    ],
    'seo_atelier': [
        (
            'Technical SEO audit',
            'A full crawl of your site with prioritised findings on '
            'indexing, speed, structure and metadata.',
            390, 8,
        ),
        (
            'Content strategy and keyword map',
            'Keyword research clustered into topics and mapped to the '
            'pages you should write next.',
            520, 11,
        ),
    ],
}

# offer_type -> (price factor, delivery factor, revisions, label)
# Higher tiers cost more, deliver faster and allow more revisions.
TIER_FACTORS = [
    ('basic', 1.0, 1.0, 1, 'Basic'),
    ('standard', 2.2, 0.7, 3, 'Standard'),
    ('premium', 4.0, 0.5, 10, 'Premium'),
]

TIER_FEATURES = {
    'basic': ['Initial consultation', 'Source files'],
    'standard': [
        'Initial consultation', 'Source files', 'Priority support',
        'Two follow-up calls',
    ],
    'premium': [
        'Initial consultation', 'Source files', 'Priority support',
        'Two follow-up calls', 'Hand-over documentation',
        'Thirty days of aftercare',
    ],
}

# (customer_username, business_username, rating, description)
REVIEWS = [
    (
        'nordlicht_gmbh', 'webcraft_studio', 5,
        'Delivered ahead of schedule and asked the right questions '
        'before writing a single line of code.',
    ),
    (
        'nordlicht_gmbh', 'pixel_forge', 5,
        'The logo landed on the second draft. Clear communication and '
        'files organised exactly as promised.',
    ),
    (
        'nordlicht_gmbh', 'datalys', 4,
        'Solid dashboard that our team actually uses. A few filters '
        'needed a second pass, handled quickly.',
    ),
    (
        'cafe_moringa', 'pixel_forge', 5,
        'Understood our brand immediately. The print package looked '
        'even better than the proofs suggested.',
    ),
    (
        'cafe_moringa', 'motionlab', 5,
        'Turned our rough phone footage into clips that genuinely '
        'perform. Subtitles were spot on.',
    ),
    (
        'cafe_moringa', 'seo_atelier', 4,
        'The audit was thorough and readable. We shipped half the '
        'fixes ourselves thanks to clear notes.',
    ),
    (
        'studio_lumen', 'webcraft_studio', 5,
        'Rebuilt our frontend without breaking a single integration. '
        'Careful, well-documented work.',
    ),
    (
        'studio_lumen', 'appwerk', 4,
        'The MVP shipped on time and testing went smoothly. Scope '
        'discussions could have started earlier.',
    ),
    (
        'studio_lumen', 'motionlab', 5,
        'The explainer video explains what our own copy never managed '
        'to. Worth every euro.',
    ),
    (
        'bikeworks', 'datalys', 5,
        'Found a reporting error we had been living with for two '
        'years, then set up something reliable.',
    ),
    (
        'bikeworks', 'appwerk', 5,
        'Patient with our changing requirements and honest about what '
        'would and would not fit the budget.',
    ),
    (
        'bikeworks', 'seo_atelier', 4,
        'Rankings moved within six weeks. The keyword map gave our '
        'small team a clear writing plan.',
    ),
]

# (customer_username, business_username, offer index, status)
ORDERS = [
    ('nordlicht_gmbh', 'webcraft_studio', 0, 'completed'),
    ('nordlicht_gmbh', 'pixel_forge', 0, 'completed'),
    ('cafe_moringa', 'motionlab', 1, 'completed'),
    ('cafe_moringa', 'pixel_forge', 1, 'in_progress'),
    ('studio_lumen', 'webcraft_studio', 1, 'in_progress'),
    ('studio_lumen', 'appwerk', 0, 'in_progress'),
    ('bikeworks', 'datalys', 0, 'completed'),
    ('bikeworks', 'seo_atelier', 0, 'cancelled'),
]
