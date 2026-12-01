import heapq
from collections import defaultdict, deque
from typing import Any

# Canonical Skill Definitions: Prerequisites, Category, Difficulty, Estimated Hours, and Real Authoritative Resources
SKILL_METADATA: dict[str, dict[str, Any]] = {
    "Python": {
        "prerequisites": [],
        "category": "programming_languages",
        "difficulty": "Beginner",
        "estimated_hours": 25.0,
        "rationale": "Foundational programming language essential for modern backend systems, automation, and machine learning architectures.",
        "resources": [
            {
                "title": "Official Python 3 Tutorial",
                "type": "documentation",
                "url": "https://docs.python.org/3/tutorial/",
                "description": "Comprehensive official reference covering language syntax, data structures, OOP, and standard libraries.",
                "is_free": True,
            },
            {
                "title": "freeCodeCamp Scientific Computing with Python",
                "type": "course",
                "url": "https://www.freecodecamp.org/learn/scientific-computing-with-python/",
                "description": "Hands-on video course with interactive coding exercises covering core Python and algorithmic thinking.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Asynchronous REST & Task Processing CLI Engine",
            "description": "Build an async CLI tool that queries public REST APIs, cleans JSON payloads, and persists records into SQLite with structured logging.",
            "deliverable": "Working Python CLI package with automated pytest coverage and type hints.",
            "tech_stack": ["Python", "httpx", "pytest", "SQLite"],
        },
    },
    "JavaScript": {
        "prerequisites": ["HTML", "CSS"],
        "category": "programming_languages",
        "difficulty": "Beginner",
        "estimated_hours": 25.0,
        "rationale": "Core execution language of the web, powering frontend UI reactivity and full-stack runtime systems.",
        "resources": [
            {
                "title": "MDN Web Docs: JavaScript Fundamentals",
                "type": "documentation",
                "url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript",
                "description": "The definitive Mozilla developer guide for ES6+ syntax, asynchronous programming, and DOM interfaces.",
                "is_free": True,
            },
            {
                "title": "JavaScript.info Modern JavaScript Tutorial",
                "type": "tutorial",
                "url": "https://javascript.info/",
                "description": "Detailed walkthrough from language basics to advanced closures, prototypes, and event loops.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Async Event-Driven Kanban Dashboard",
            "description": "Build a modular drag-and-drop task dashboard using vanilla ES6+ modules, local storage caching, and custom events.",
            "deliverable": "Clean vanilla JavaScript application with zero third-party UI dependencies.",
            "tech_stack": ["JavaScript", "HTML5", "CSS3"],
        },
    },
    "TypeScript": {
        "prerequisites": ["JavaScript"],
        "category": "programming_languages",
        "difficulty": "Intermediate",
        "estimated_hours": 20.0,
        "rationale": "Adds static typing and compile-time verification to JavaScript, reducing production runtime bugs in large codebases.",
        "resources": [
            {
                "title": "TypeScript Official Handbook",
                "type": "documentation",
                "url": "https://www.typescriptlang.org/docs/handbook/intro.html",
                "description": "Authoritative guide on union types, generics, interfaces, narrowing, and configuration.",
                "is_free": True,
            },
            {
                "title": "Total TypeScript Tutorials",
                "type": "course",
                "url": "https://www.totaltypescript.com/tutorials",
                "description": "Practical interactive challenges covering advanced type gymnastics and real-world patterns.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Strictly-Typed E-Commerce State Management Engine",
            "description": "Architect a type-safe shopping cart and checkout state store with discriminated unions, generic actions, and immutable reducers.",
            "deliverable": "Published TypeScript module with full .d.ts definitions and 100% type assertion test coverage.",
            "tech_stack": ["TypeScript", "Vitest"],
        },
    },
    "FastAPI": {
        "prerequisites": ["Python"],
        "category": "frameworks",
        "difficulty": "Intermediate",
        "estimated_hours": 20.0,
        "rationale": "High-performance Python ASGI web framework standard for building robust production microservices and ML serving APIs.",
        "resources": [
            {
                "title": "FastAPI Official Documentation & Tutorial",
                "type": "documentation",
                "url": "https://fastapi.tiangolo.com/tutorial/",
                "description": "Step-by-step tutorial covering path operations, Pydantic validation, dependency injection, and security.",
                "is_free": True,
            },
            {
                "title": "FastAPI First Steps Guide",
                "type": "tutorial",
                "url": "https://fastapi.tiangolo.com/learn/",
                "description": "Official learning track for structuring production applications and background tasks.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Production REST API with JWT Auth & Async SQLAlchemy",
            "description": "Develop a modular REST API with Argon2id password hashing, JWT authentication, role-based access, and OpenAPI auto-documentation.",
            "deliverable": "Complete FastAPI application with pytest integration tests and SQLite/PostgreSQL support.",
            "tech_stack": ["Python", "FastAPI", "SQLAlchemy", "Pydantic", "Pytest"],
        },
    },
    "React": {
        "prerequisites": ["JavaScript", "HTML", "CSS"],
        "category": "frameworks",
        "difficulty": "Intermediate",
        "estimated_hours": 30.0,
        "rationale": "Leading declarative component-based UI library widely demanded across modern web applications.",
        "resources": [
            {
                "title": "React.dev Learn React Guide",
                "type": "documentation",
                "url": "https://react.dev/learn",
                "description": "The official new React documentation emphasizing functional components, hooks, and immutable state.",
                "is_free": True,
            },
            {
                "title": "freeCodeCamp Front End Development Libraries",
                "type": "course",
                "url": "https://www.freecodecamp.org/learn/front-end-development-libraries/",
                "description": "Structured curriculum covering React state, props, lifecycle, and component architecture.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Analytics Dashboard with Real-Time Charting & Filtering",
            "description": "Build a responsive SaaS dashboard featuring customized charts, dark mode toggle, pagination, and debounce search.",
            "deliverable": "Vite-powered React SPA with reusable modular UI components and Tailwind styling.",
            "tech_stack": ["React", "Vite", "Tailwind CSS", "Lucide Icons"],
        },
    },
    "Docker": {
        "prerequisites": ["Linux"],
        "category": "cloud",
        "difficulty": "Intermediate",
        "estimated_hours": 18.0,
        "rationale": "Containerization standard enabling consistent execution across local development, staging, and cloud production environments.",
        "resources": [
            {
                "title": "Docker Official Getting Started Guide",
                "type": "documentation",
                "url": "https://docs.docker.com/get-started/",
                "description": "Official guide explaining images, containers, multi-stage builds, and container networking.",
                "is_free": True,
            },
            {
                "title": "Docker Documentation: Dockerfile Best Practices",
                "type": "tutorial",
                "url": "https://docs.docker.com/develop/develop-images/instructions/",
                "description": "Industry best practices for optimizing image layer cache, size, and non-root security.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Multi-Service Containerized Web Stack",
            "description": "Create optimized multi-stage Dockerfiles for frontend and backend, orchestrated with Docker Compose, healthchecks, and volume persistence.",
            "deliverable": "Repository with docker-compose.yml running React, FastAPI, PostgreSQL, and Redis simultaneously with one command.",
            "tech_stack": ["Docker", "Docker Compose", "Nginx", "PostgreSQL"],
        },
    },
    "Kubernetes": {
        "prerequisites": ["Docker", "Linux"],
        "category": "cloud",
        "difficulty": "Advanced",
        "estimated_hours": 35.0,
        "rationale": "Industry-standard container orchestration platform powering automated scaling, self-healing, and declarative zero-downtime rollouts.",
        "resources": [
            {
                "title": "Kubernetes Official Tutorials & Concepts",
                "type": "documentation",
                "url": "https://kubernetes.io/docs/tutorials/",
                "description": "Interactive official tutorials for Pods, Deployments, Services, Ingress, and ConfigMaps.",
                "is_free": True,
            },
            {
                "title": "Kubernetes Official Interactive Minikube Guide",
                "type": "tutorial",
                "url": "https://minikube.sigs.k8s.io/docs/start/",
                "description": "Local development cluster guide for running and debugging K8s workloads.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Resilient Microservices Deployment with HPA and Ingress",
            "description": "Write declarative K8s manifests deploying a microservice with rolling updates, Horizontal Pod Autoscaler, Secrets, and Ingress routing.",
            "deliverable": "Production-ready K8s manifest directory tested on Minikube or Kind.",
            "tech_stack": ["Kubernetes", "Minikube", "YAML", "kubectl"],
        },
    },
    "PostgreSQL": {
        "prerequisites": ["SQL"],
        "category": "databases",
        "difficulty": "Intermediate",
        "estimated_hours": 20.0,
        "rationale": "Enterprise-grade open-source relational database known for ACID reliability, JSON support, and robust indexing capabilities.",
        "resources": [
            {
                "title": "Official PostgreSQL Tutorial & Reference",
                "type": "documentation",
                "url": "https://www.postgresql.org/docs/current/tutorial.html",
                "description": "The official reference manual explaining schemas, constraints, indexing, transactions, and performance tuning.",
                "is_free": True,
            },
            {
                "title": "PostgreSQL Exercises Interactive Practice",
                "type": "tutorial",
                "url": "https://pgexercises.com/",
                "description": "Hands-on query exercises covering aggregation, window functions, and recursive CTEs.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "High-Performance Relational Schema with Index Optimization",
            "description": "Design an indexed relational schema supporting multi-tenant isolation, UUID keys, foreign key cascading, and EXPLAIN ANALYZE query verification.",
            "deliverable": "SQL migration files with realistic benchmark query execution plans.",
            "tech_stack": ["PostgreSQL", "SQL", "pgAdmin"],
        },
    },
    "SQL": {
        "prerequisites": [],
        "category": "programming_languages",
        "difficulty": "Beginner",
        "estimated_hours": 15.0,
        "rationale": "The universal language for structured relational data querying, aggregation, and transactional modification.",
        "resources": [
            {
                "title": "W3Schools SQL Tutorial & Practice",
                "type": "tutorial",
                "url": "https://www.w3schools.com/sql/",
                "description": "Clear foundational tutorial on SELECT, JOIN, GROUP BY, HAVING, and subqueries.",
                "is_free": True,
            },
            {
                "title": "SQLBolt Interactive Lessons",
                "type": "course",
                "url": "https://sqlbolt.com/",
                "description": "Interactive browser-based exercises teaching relational concepts step-by-step.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "E-Commerce Reporting & Business Intelligence Queries",
            "description": "Formulate analytical SQL queries calculating monthly cohort retention, top selling categories, and running customer totals using window functions.",
            "deliverable": "Well-documented SQL query suite tested against standard relational datasets.",
            "tech_stack": ["SQL", "SQLite", "PostgreSQL"],
        },
    },
    "Redis": {
        "prerequisites": ["Linux"],
        "category": "databases",
        "difficulty": "Intermediate",
        "estimated_hours": 12.0,
        "rationale": "In-memory data structure store leveraged globally for sub-millisecond caching, session storage, and rate limiting.",
        "resources": [
            {
                "title": "Redis Official Getting Started Documentation",
                "type": "documentation",
                "url": "https://redis.io/docs/latest/get-started/",
                "description": "Official docs covering strings, hashes, sets, sorted sets, streams, and TTL keys.",
                "is_free": True,
            },
            {
                "title": "Redis University Free Courses",
                "type": "course",
                "url": "https://university.redis.com/",
                "description": "Free developer courses taught by core Redis architects on caching and data structures.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Distributed Caching & API Rate Limiter",
            "description": "Implement the cache-aside pattern with automatic invalidation and a sliding window rate limiter protecting web endpoints.",
            "deliverable": "Python or Node.js middleware module with Redis test containers.",
            "tech_stack": ["Redis", "Python", "Docker"],
        },
    },
    "Go": {
        "prerequisites": [],
        "category": "programming_languages",
        "difficulty": "Intermediate",
        "estimated_hours": 24.0,
        "rationale": "Lightweight, statically typed language engineered for extreme concurrency, cloud microservices, and high-throughput networking.",
        "resources": [
            {
                "title": "A Tour of Go (Official Interactive Tour)",
                "type": "tutorial",
                "url": "https://go.dev/tour/",
                "description": "Official interactive tutorial covering Go syntax, structs, slices, interfaces, and goroutines.",
                "is_free": True,
            },
            {
                "title": "Go Official Tutorial: Get Started with Go",
                "type": "documentation",
                "url": "https://go.dev/doc/tutorial/",
                "description": "Hands-on guide on building modules, multi-package repositories, and unit testing in Go.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Concurrent URL Health Checker & Worker Pool",
            "description": "Build a CLI application that checks endpoint statuses concurrently using goroutines, channels, and context timeouts.",
            "deliverable": "Compiled Go binary with race-condition tests (`go test -race`).",
            "tech_stack": ["Go", "Standard Library", "Goroutines"],
        },
    },
    "Linux": {
        "prerequisites": [],
        "category": "cloud",
        "difficulty": "Beginner",
        "estimated_hours": 15.0,
        "rationale": "Operating system underlying nearly all cloud infrastructure, containers, and web servers.",
        "resources": [
            {
                "title": "Ubuntu Command Line for Beginners",
                "type": "tutorial",
                "url": "https://ubuntu.com/tutorials/command-line-for-beginners",
                "description": "Official tutorial covering navigation, file permissions, pipes, and shell navigation.",
                "is_free": True,
            },
            {
                "title": "Linux Journey (Free Interactive Guide)",
                "type": "course",
                "url": "https://linuxjourney.com/",
                "description": "Structured guide covering processes, systemd, text wrangling, and networking.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Server Hardening & Automated Backup Script",
            "description": "Author a shell script that sets up UFW firewalls, configures SSH keys, and runs an automated daily encrypted backup cron job.",
            "deliverable": "Tested Bash script with idempotent execution checks.",
            "tech_stack": ["Bash", "Linux", "systemd", "cron"],
        },
    },
    "Git": {
        "prerequisites": [],
        "category": "tools",
        "difficulty": "Beginner",
        "estimated_hours": 10.0,
        "rationale": "Industry-standard distributed version control system indispensable for professional team collaboration.",
        "resources": [
            {
                "title": "Pro Git Book (Official Free Book)",
                "type": "documentation",
                "url": "https://git-scm.com/book/en/v2",
                "description": "The definitive comprehensive book written by Scott Chacon on Git architecture and workflows.",
                "is_free": True,
            },
            {
                "title": "Git Official Reference Documentation",
                "type": "documentation",
                "url": "https://git-scm.com/doc",
                "description": "Command reference and man pages for everyday branching, rebase, and bisect.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Feature Branch & Interactive Rebase Workflow",
            "description": "Practice professional trunk-based development with clean squash rebases, semantic commit messages, and conflict resolution.",
            "deliverable": "Demonstrated GitHub repository showcasing clean atomic git log history.",
            "tech_stack": ["Git", "GitHub"],
        },
    },
    "CI/CD": {
        "prerequisites": ["Git"],
        "category": "cloud",
        "difficulty": "Intermediate",
        "estimated_hours": 15.0,
        "rationale": "Continuous Integration & Continuous Delivery automates test execution, artifact builds, and deployments on every commit.",
        "resources": [
            {
                "title": "GitHub Actions Documentation: Quickstart",
                "type": "documentation",
                "url": "https://docs.github.com/en/actions/quickstart",
                "description": "Official guide on defining workflows, triggers, runners, and secrets.",
                "is_free": True,
            },
            {
                "title": "GitHub Actions: Understanding GitHub Actions",
                "type": "tutorial",
                "url": "https://docs.github.com/en/actions/about-continuous-integration",
                "description": "Concepts behind continuous integration pipelines, status checks, and branch protection.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "End-to-End Automated CI/CD Pipeline",
            "description": "Configure a GitHub Actions pipeline that lints code, executes pytest with code coverage gates, builds a Docker image, and runs security checks.",
            "deliverable": "Working `.github/workflows/ci.yml` pipeline with passing green status badges.",
            "tech_stack": ["GitHub Actions", "Docker", "Pytest", "Git"],
        },
    },
    "Machine Learning": {
        "prerequisites": ["Python"],
        "category": "machine_learning",
        "difficulty": "Intermediate",
        "estimated_hours": 35.0,
        "rationale": "Mathematical modeling framework enabling predictive analytics, classification, regression, and pattern discovery from data.",
        "resources": [
            {
                "title": "Scikit-Learn Getting Started & Tutorials",
                "type": "documentation",
                "url": "https://scikit-learn.org/stable/getting_started.html",
                "description": "Official tutorial explaining estimator interfaces, cross-validation, pipelines, and evaluation metrics.",
                "is_free": True,
            },
            {
                "title": "Google Machine Learning Crash Course",
                "type": "course",
                "url": "https://developers.google.com/machine-learning/crash-course",
                "description": "Google's fast-paced practical introduction to ML fundamentals and loss functions.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Customer Churn Prediction Pipeline",
            "description": "Develop a reproducible scikit-learn pipeline performing feature scaling, categorical one-hot encoding, model training, and ROC-AUC evaluation.",
            "deliverable": "Complete Jupyter notebook or modular script saving the serialized model pipeline artifact.",
            "tech_stack": ["Python", "Scikit-learn", "Pandas", "NumPy"],
        },
    },
    "Deep Learning": {
        "prerequisites": ["Machine Learning", "Python"],
        "category": "machine_learning",
        "difficulty": "Advanced",
        "estimated_hours": 40.0,
        "rationale": "Multi-layer neural networks capable of learning hierarchical representations from unstructured text, image, and tabular datasets.",
        "resources": [
            {
                "title": "PyTorch Official Tutorials: Learn the Basics",
                "type": "documentation",
                "url": "https://pytorch.org/tutorials/beginner/basics/intro.html",
                "description": "Official introductory series covering Tensors, Datasets, DataLoaders, Autograd, and Neural Networks.",
                "is_free": True,
            },
            {
                "title": "Fast.ai Practical Deep Learning for Coders",
                "type": "course",
                "url": "https://course.fast.ai/",
                "description": "Highly acclaimed free practical deep learning course focusing on real-world models.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Image & Feature Classification Neural Network",
            "description": "Implement a custom PyTorch module with convolutional or dense layers, dropout regularization, AdamW optimizer, and validation loss tracking.",
            "deliverable": "Trained PyTorch model with training curves and test set accuracy evaluation.",
            "tech_stack": ["Python", "PyTorch", "NumPy"],
        },
    },
    "Natural Language Processing": {
        "prerequisites": ["Machine Learning", "Python"],
        "category": "machine_learning",
        "difficulty": "Advanced",
        "estimated_hours": 35.0,
        "rationale": "Computational analysis and generation of human language, vital for search, semantic matching, and language agent systems.",
        "resources": [
            {
                "title": "Hugging Face Official NLP Course",
                "type": "course",
                "url": "https://huggingface.co/learn/nlp-course/",
                "description": "Comprehensive free course covering transformer architectures, tokenizers, fine-tuning, and evaluation.",
                "is_free": True,
            },
            {
                "title": "Hugging Face Transformers Documentation",
                "type": "documentation",
                "url": "https://huggingface.co/docs/transformers/index",
                "description": "Official API reference for state-of-the-art pretrained models and pipelines.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Semantic Job Description Keyword & Skill Extractor",
            "description": "Build an NLP pipeline using spaCy and transformer embeddings to extract entity phrases and compute semantic document embeddings.",
            "deliverable": "Working Python NLP module with precision/recall evaluation against a ground-truth dataset.",
            "tech_stack": ["Python", "Hugging Face", "spaCy", "Scikit-learn"],
        },
    },
    "AWS": {
        "prerequisites": ["Linux"],
        "category": "cloud",
        "difficulty": "Intermediate",
        "estimated_hours": 30.0,
        "rationale": "The most widely adopted cloud computing provider, hosting core enterprise infrastructure, computing, and managed databases.",
        "resources": [
            {
                "title": "AWS Official Getting Started Resource Center",
                "type": "documentation",
                "url": "https://aws.amazon.com/getting-started/",
                "description": "Official tutorials for EC2, S3, IAM, Lambda, and RDS setups.",
                "is_free": True,
            },
            {
                "title": "AWS Skill Builder Free Digital Training",
                "type": "course",
                "url": "https://aws.amazon.com/training/digital/",
                "description": "Free official video courses provided directly by Amazon Web Services.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Serverless API Deployment with AWS Lambda & S3",
            "description": "Deploy an automated serverless application storing uploaded documents in S3 and processing them via Lambda functions.",
            "deliverable": "Infrastructure configuration scripts with verified cloud endpoint execution.",
            "tech_stack": ["AWS", "AWS Lambda", "S3", "IAM"],
        },
    },
    "HTML": {
        "prerequisites": [],
        "category": "programming_languages",
        "difficulty": "Beginner",
        "estimated_hours": 8.0,
        "rationale": "The foundational semantic markup language defining structure and content across all web applications.",
        "resources": [
            {
                "title": "MDN Web Docs: HTML Basics",
                "type": "documentation",
                "url": "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content",
                "description": "Authoritative guide on semantic elements, accessibility, forms, and document structure.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Accessible Semantic Document Structure",
            "description": "Construct an accessible, WCAG-compliant web document structure with proper landmarks and form controls.",
            "deliverable": "Validated semantic HTML template.",
            "tech_stack": ["HTML5"],
        },
    },
    "CSS": {
        "prerequisites": ["HTML"],
        "category": "programming_languages",
        "difficulty": "Beginner",
        "estimated_hours": 12.0,
        "rationale": "Styling and visual presentation language essential for crafting responsive, appealing web interfaces.",
        "resources": [
            {
                "title": "MDN Web Docs: CSS Overview",
                "type": "documentation",
                "url": "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Styling_basics",
                "description": "Comprehensive guide on Flexbox, CSS Grid, media queries, and responsive layouts.",
                "is_free": True,
            },
        ],
        "project": {
            "title": "Responsive Grid & Flexbox Layout",
            "description": "Build a responsive grid and card layout that adapts seamlessly across mobile, tablet, and desktop breakpoints without UI frameworks.",
            "deliverable": "Pure CSS stylesheet demonstrating responsive flex and grid patterns.",
            "tech_stack": ["CSS3", "HTML5"],
        },
    },
}

# Category Base Importance Weights
CATEGORY_IMPORTANCE: dict[str, int] = {
    "programming_languages": 60,
    "frameworks": 50,
    "databases": 45,
    "cloud": 45,
    "machine_learning": 40,
    "tools": 30,
}

# Priority Multiplier for Target Job Missing Skills
PRIORITY_IMPORTANCE: dict[str, int] = {
    "HIGH": 300,
    "MEDIUM": 200,
    "LOW": 100,
}


class SkillGraphEngine:
    """
    Deterministic skill dependency resolution and personalized learning roadmap engine.
    Constructs a Directed Acyclic Graph (DAG) over skill prerequisites and schedules
    milestones using dependency topological sorting and multi-criteria priority ranking.
    """

    def __init__(self, metadata: dict[str, dict[str, Any]] | None = None):
        self.metadata = metadata or SKILL_METADATA
        self._ancestors_cache: dict[str, set[str]] = {}

    def get_prerequisites(self, skill: str) -> list[str]:
        """Returns direct prerequisites for a skill, if known."""
        info = self.metadata.get(skill)
        if info:
            return list(info.get("prerequisites", []))
        return []

    def get_all_ancestors(self, skill: str) -> set[str]:
        """Returns all transitive prerequisite ancestors for a skill (cached per DAG instance)."""
        if skill in self._ancestors_cache:
            return set(self._ancestors_cache[skill])

        ancestors: set[str] = set()
        queue = deque(self.get_prerequisites(skill))
        while queue:
            curr = queue.popleft()
            if curr not in ancestors:
                ancestors.add(curr)
                for prereq in self.get_prerequisites(curr):
                    if prereq not in ancestors:
                        queue.append(prereq)
        self._ancestors_cache[skill] = ancestors
        return set(ancestors)

    def compute_importance_score(self, skill: str, priority: str = "MEDIUM") -> int:
        """
        Computes a deterministic base importance score:
        Score = Priority Weight + Category Weight + Difficulty Adjustment
        """
        p_val = PRIORITY_IMPORTANCE.get(priority.upper(), 150)
        info = self.metadata.get(skill, {})
        category = info.get("category", "tools")
        c_val = CATEGORY_IMPORTANCE.get(category, 30)

        difficulty = info.get("difficulty", "Intermediate")
        diff_val = 15 if difficulty == "Beginner" else (10 if difficulty == "Intermediate" else 5)

        return p_val + c_val + diff_val

    def generate_roadmap(
        self,
        missing_skills: list[dict[str, Any]],
        candidate_skills: dict[str, list[str]] | None = None,
        target_role: str = "Target Position",
    ) -> dict[str, Any]:
        """
        Generates a structured, sequentially ordered learning roadmap for missing skills:
        1. Identifies which prerequisites the candidate already possesses.
        2. Injects any critical missing prerequisites required to unlock advanced skills.
        3. Builds the DAG of dependencies.
        4. Applies deterministic priority-topological sorting (prerequisites always precede dependents).
        5. Decorates each milestone with authentic resources, hours, and hands-on project.
        """
        # Collect candidate known skills into a flat canonical set
        known_skills: set[str] = set()
        if candidate_skills:
            for cat_list in candidate_skills.values():
                for s in cat_list:
                    known_skills.add(s)

        # Normalize missing skills map {skill_name: priority}
        target_skills_priority: dict[str, str] = {}
        target_skills_category: dict[str, str] = {}
        for item in missing_skills:
            s_name = item.get("skill")
            if not s_name:
                continue
            priority = item.get("priority", "MEDIUM")
            category = item.get("category", "tools")
            target_skills_priority[s_name] = priority
            target_skills_category[s_name] = category

        # Identify all skills that need to be learned (target skills + missing ancestors)
        all_skills_to_learn: set[str] = set(target_skills_priority.keys())
        for skill in list(all_skills_to_learn):
            ancestors = self.get_all_ancestors(skill)
            for anc in ancestors:
                if anc not in known_skills and anc not in all_skills_to_learn:
                    all_skills_to_learn.add(anc)
                    # Missing prerequisite inherits HIGH priority if enabling a high skill
                    target_skills_priority[anc] = "HIGH"
                    if anc in self.metadata:
                        target_skills_category[anc] = self.metadata[anc].get("category", "tools")

        # Build DAG: in_degree and dependents graph
        # An edge exists U -> V if U is prerequisite of V
        dependents = defaultdict(list)
        in_degree = defaultdict(int)
        for s in all_skills_to_learn:
            in_degree[s] = 0

        for skill in all_skills_to_learn:
            prereqs = self.get_prerequisites(skill)
            for p in prereqs:
                if p in all_skills_to_learn:
                    dependents[p].append(skill)
                    in_degree[skill] += 1

        # Priority Queue for Kahn's algorithm
        # We want:
        # 1. Zero in-degree (all required prerequisites satisfied)
        # 2. Highest importance score first
        # 3. Alphabetical tie-breaking (for 100% deterministic reproducibility)
        # In Python heapq is a min-heap, so we push (-importance_score, skill_name)
        ready_heap: list[tuple[int, str]] = []
        for s in all_skills_to_learn:
            if in_degree[s] == 0:
                score = self.compute_importance_score(s, target_skills_priority.get(s, "MEDIUM"))
                heapq.heappush(ready_heap, (-score, s))

        ordered_skills: list[str] = []
        while ready_heap:
            _neg_score, curr = heapq.heappop(ready_heap)
            ordered_skills.append(curr)

            for nxt in dependents[curr]:
                in_degree[nxt] -= 1
                if in_degree[nxt] == 0:
                    nxt_score = self.compute_importance_score(
                        nxt, target_skills_priority.get(nxt, "MEDIUM")
                    )
                    heapq.heappush(ready_heap, (-nxt_score, nxt))

        # Check for any remaining in_degree (cycle protection fallback)
        if len(ordered_skills) < len(all_skills_to_learn):
            remaining = [s for s in all_skills_to_learn if s not in ordered_skills]
            remaining.sort(
                key=lambda x: (
                    -self.compute_importance_score(x, target_skills_priority.get(x, "MEDIUM")),
                    x,
                )
            )
            ordered_skills.extend(remaining)

        # Assemble milestones
        milestones: list[dict[str, Any]] = []
        total_hours = 0.0

        for idx, skill_name in enumerate(ordered_skills, start=1):
            info = self.metadata.get(skill_name, {})
            est_hours = float(info.get("estimated_hours", 15.0))
            total_hours += est_hours

            prereqs = self.get_prerequisites(skill_name)
            prereqs_status = [
                {"skill": p, "already_mastered": p in known_skills}
                for p in prereqs
            ]

            priority = target_skills_priority.get(skill_name, "MEDIUM")
            category = target_skills_category.get(
                skill_name, info.get("category", "tools")
            )
            diff_level = info.get("difficulty", "Intermediate")
            rationale = info.get(
                "rationale",
                f"Essential technical competency specified in requirements for {target_role}."
            )
            resources = info.get("resources", [
                {
                    "title": f"{skill_name} Official Reference",
                    "type": "documentation",
                    "url": "https://devdocs.io/",
                    "description": f"Standard developer reference for {skill_name}.",
                    "is_free": True,
                }
            ])
            project = info.get("project", {
                "title": f"{skill_name} Practical Application",
                "description": f"Design and implement a working feature utilizing {skill_name} with automated tests.",
                "deliverable": f"Functional code repository demonstrating {skill_name} best practices.",
                "tech_stack": [skill_name],
            })

            milestone = {
                "order_index": idx,
                "skill_name": skill_name,
                "category": category,
                "priority": priority,
                "difficulty_level": diff_level,
                "estimated_hours": est_hours,
                "why_recommended": rationale,
                "prerequisites": prereqs_status,
                "resources": resources,
                "project": project,
                "status": "NOT_STARTED",
                "completed_at": None,
            }
            milestones.append(milestone)

        return {
            "target_role": target_role,
            "total_skills": len(milestones),
            "completed_skills": 0,
            "total_estimated_hours": round(total_hours, 1),
            "completed_hours": 0.0,
            "completion_percentage": 0.0,
            "status": "NOT_STARTED",
            "milestones": milestones,
        }


skill_graph_engine = SkillGraphEngine()
