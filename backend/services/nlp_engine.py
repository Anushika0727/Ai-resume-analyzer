"""NLP and Machine Learning analysis engine for skill extraction and resume-job gap analysis.

Performs:
1. Text preprocessing and normalization.
2. Skill extraction using an extensive, categorised taxonomy with alias matching.
3. TF-IDF vectorization and cosine similarity computation.
4. Skill match percentage calculation.
5. Overall weighted compatibility score.
6. Experience indicator detection.
7. Strengths and improvement suggestion synthesis.
8. Personalized learning roadmap generation with priorities, curriculum topics, resources, and durations.
"""
import re
from typing import Any, Dict, List, Set, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ---------------------------------------------------------------------------
# Skill Taxonomy Definition
# ---------------------------------------------------------------------------
SKILL_TAXONOMY: Dict[str, Dict[str, Any]] = {
    # --- Programming Languages ---
    "Python": {
        "category": "Programming Languages",
        "aliases": ["python", "python3", "py"],
        "why": "Python is a versatile industry-standard language essential for backend services, scripting, data engineering, and AI/ML.",
        "topics": ["Core Python syntax & data structures", "OOP and functional paradigms", "Virtual environments & package management", "Asynchronous programming (asyncio)"],
        "resources": [{"title": "Python for Everybody", "provider": "Coursera"}, {"title": "Official Python Tutorial", "provider": "Python.org"}, {"title": "Automate the Boring Stuff", "provider": "Al Sweigart"}],
        "duration": "2–3 weeks",
        "default_priority": "high",
    },
    "JavaScript": {
        "category": "Programming Languages",
        "aliases": ["javascript", "js", "es6", "ecmascript"],
        "why": "JavaScript powers modern web interactivity and forms the backbone of both frontend and full-stack development.",
        "topics": ["ES6+ syntax & modern features", "DOM manipulation & event loops", "Promises and Async/Await", "Modular JavaScript architecture"],
        "resources": [{"title": "JavaScript Guide", "provider": "MDN Web Docs"}, {"title": "JavaScript Algorithms & Data Structures", "provider": "freeCodeCamp"}, {"title": "Modern JavaScript Tutorial", "provider": "javascript.info"}],
        "duration": "2–3 weeks",
        "default_priority": "high",
    },
    "TypeScript": {
        "category": "Programming Languages",
        "aliases": ["typescript", "ts"],
        "why": "TypeScript adds static typing to JavaScript, catching runtime bugs early and scaling large enterprise codebases.",
        "topics": ["Type annotations, interfaces & types", "Generics and union types", "Strict mode & tsconfig setup", "Integrating TypeScript with React/Node"],
        "resources": [{"title": "TypeScript Handbook", "provider": "TypeScriptlang.org"}, {"title": "Understanding TypeScript", "provider": "Udemy"}, {"title": "Total TypeScript Tutorials", "provider": "Matt Pocock"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "Java": {
        "category": "Programming Languages",
        "aliases": ["java", "jdk", "jvm"],
        "why": "Java is heavily utilized in enterprise systems, banking infrastructure, and scalable backend platforms.",
        "topics": ["Object-Oriented Programming (OOP)", "Java Collections Framework", "Multithreading and Concurrency", "JVM fundamentals & Maven/Gradle"],
        "resources": [{"title": "Java Programming Masterclass", "provider": "Coursera / Udemy"}, {"title": "Java Tutorials", "provider": "Oracle Docs"}, {"title": "Codecademy Learn Java", "provider": "Codecademy"}],
        "duration": "3–4 weeks",
        "default_priority": "high",
    },
    "C++": {
        "category": "Programming Languages",
        "aliases": ["c++", "cpp"],
        "why": "C++ delivers extreme runtime performance and hardware control for game engines, OS components, and high-frequency systems.",
        "topics": ["Pointers & memory management", "STL algorithms & containers", "Modern C++ (C++17/20) features", "Object-oriented & template design"],
        "resources": [{"title": "Learn C++ Course", "provider": "learncpp.com"}, {"title": "C++ Nanodegree", "provider": "Udacity"}],
        "duration": "4–5 weeks",
        "default_priority": "high",
    },
    "C#": {
        "category": "Programming Languages",
        "aliases": ["c#", "csharp", "c sharp"],
        "why": "C# is Microsoft's primary enterprise language for .NET web development, desktop tools, and Unity game creation.",
        "topics": ["C# syntax and OOP principles", "LINQ and async tasks", ".NET Core runtime", "Dependency injection and unit testing"],
        "resources": [{"title": "C# Documentation", "provider": "Microsoft Learn"}, {"title": "C# Fundamentals", "provider": "Pluralsight"}],
        "duration": "2–3 weeks",
        "default_priority": "high",
    },
    "Go": {
        "category": "Programming Languages",
        "aliases": ["go", "golang"],
        "why": "Go provides top-tier concurrent processing and simplicity for modern microservices and cloud tooling (Docker, Kubernetes).",
        "topics": ["Goroutines and Channels", "Interfaces and structs", "Standard library & net/http", "Package organization and testing"],
        "resources": [{"title": "A Tour of Go", "provider": "Go.dev"}, {"title": "Go by Example", "provider": "gobyexample.com"}],
        "duration": "2–3 weeks",
        "default_priority": "medium",
    },
    "Rust": {
        "category": "Programming Languages",
        "aliases": ["rust", "rustlang"],
        "why": "Rust delivers memory safety without garbage collection, making it the premier choice for systems programming and WebAssembly.",
        "topics": ["Ownership, borrowing & lifetimes", "Structs, enums & pattern matching", "Cargo build system", "Error handling and traits"],
        "resources": [{"title": "The Rust Programming Language Book", "provider": "Rust-lang.org"}, {"title": "Rustlings Course", "provider": "GitHub"}],
        "duration": "3–4 weeks",
        "default_priority": "medium",
    },
    "SQL": {
        "category": "Programming Languages",
        "aliases": ["sql", "structured query language"],
        "why": "SQL is universally required for data retrieval, analytics, database design, and business intelligence.",
        "topics": ["SELECT, JOINs & GROUP BY aggregations", "Subqueries and Window Functions", "Indexing, schema design & optimization", "Transactions and ACID compliance"],
        "resources": [{"title": "SQL for Data Science", "provider": "Coursera"}, {"title": "SQLZoo Interactive Tutorials", "provider": "SQLZoo"}, {"title": "PostgreSQL Tutorial", "provider": "postgresqltutorial.com"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "HTML": {
        "category": "Programming Languages",
        "aliases": ["html", "html5"],
        "why": "HTML provides the semantic structure of all web applications and accessibility compliance.",
        "topics": ["Semantic HTML tags", "Forms and validation", "SEO and Web Accessibility (ARIA)"],
        "resources": [{"title": "HTML Introduction", "provider": "MDN Web Docs"}],
        "duration": "1 week",
        "default_priority": "low",
    },
    "CSS": {
        "category": "Programming Languages",
        "aliases": ["css", "css3"],
        "why": "CSS shapes visual design, fluid layouts, typography, and responsive user experiences.",
        "topics": ["Flexbox and CSS Grid", "Responsive media queries", "CSS variables & animations"],
        "resources": [{"title": "CSS Complete Course", "provider": "web.dev / MDN"}],
        "duration": "1–2 weeks",
        "default_priority": "low",
    },

    # --- Web & Frontend Frameworks ---
    "React": {
        "category": "Web & Frontend",
        "aliases": ["react", "react.js", "reactjs"],
        "why": "React is the dominant frontend UI library worldwide, widely adopted by startups and Fortune 500 tech teams.",
        "topics": ["JSX and Component lifecycle", "Hooks (useState, useEffect, useMemo, useCallback)", "State management (Zustand/Redux)", "Performance optimization & reconciliation"],
        "resources": [{"title": "React Official Docs & Tutorials", "provider": "react.dev"}, {"title": "Full Stack Open", "provider": "University of Helsinki"}, {"title": "Epic React", "provider": "Kent C. Dodds"}],
        "duration": "2–3 weeks",
        "default_priority": "high",
    },
    "Next.js": {
        "category": "Web & Frontend",
        "aliases": ["next.js", "nextjs", "next js"],
        "why": "Next.js enables server-side rendering (SSR), static site generation (SSG), and production-grade full-stack React apps.",
        "topics": ["App Router and Server Components (RSC)", "Data fetching and caching strategies", "Server Actions and Route Handlers", "Deployment and edge optimization"],
        "resources": [{"title": "Next.js Learn Interactive Course", "provider": "Nextjs.org"}, {"title": "Building Modern Apps with Next.js", "provider": "Vercel Docs"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "Vue.js": {
        "category": "Web & Frontend",
        "aliases": ["vue", "vue.js", "vuejs"],
        "why": "Vue provides an intuitive, highly approachable, and progressive framework for modern single-page applications.",
        "topics": ["Reactivity system and Composition API", "Directives and Template syntax", "Pinia state management", "Vue Router"],
        "resources": [{"title": "Official Vue 3 Guide", "provider": "vuejs.org"}, {"title": "Vue Mastery Tutorials", "provider": "VueMastery"}],
        "duration": "1–2 weeks",
        "default_priority": "medium",
    },
    "Angular": {
        "category": "Web & Frontend",
        "aliases": ["angular", "angularjs", "angular 2+"],
        "why": "Angular is a comprehensive, opinionated TypeScript framework ideal for large enterprise web applications.",
        "topics": ["Components, Modules & Services", "RxJS and Observables", "Dependency Injection", "Signals and Routing"],
        "resources": [{"title": "Angular Official Documentation", "provider": "angular.dev"}, {"title": "Tour of Heroes", "provider": "Angular"}],
        "duration": "2–3 weeks",
        "default_priority": "medium",
    },
    "Tailwind CSS": {
        "category": "Web & Frontend",
        "aliases": ["tailwind", "tailwindcss", "tailwind css"],
        "why": "Tailwind CSS drastically accelerates UI styling with utility-first classes, design tokens, and clean responsive workflows.",
        "topics": ["Utility class composition", "Responsive and state variants (hover/focus)", "Custom themes and plugins in tailwind.config", "Reusability and component extraction"],
        "resources": [{"title": "Tailwind CSS Docs", "provider": "tailwindcss.com"}, {"title": "Tailwind Labs Tutorials", "provider": "YouTube"}],
        "duration": "1 week",
        "default_priority": "medium",
    },
    "Redux": {
        "category": "Web & Frontend",
        "aliases": ["redux", "redux toolkit", "rtk"],
        "why": "Redux provides predictable, centralized state management with time-travel debugging for complex frontend applications.",
        "topics": ["Redux Toolkit (RTK) slices", "Immutability & reducers", "RTK Query for API caching", "Async thunks"],
        "resources": [{"title": "Redux Essentials Tutorial", "provider": "redux.js.org"}],
        "duration": "1 week",
        "default_priority": "medium",
    },

    # --- Backend & Server Frameworks ---
    "Node.js": {
        "category": "Backend & Frameworks",
        "aliases": ["node", "node.js", "nodejs"],
        "why": "Node.js allows high-throughput, non-blocking asynchronous event-driven backend engineering using JavaScript.",
        "topics": ["Event loop, streams & buffers", "NPM package ecosystem", "Building REST APIs", "Security, auth, and error handling"],
        "resources": [{"title": "Node.js Guide", "provider": "nodejs.org"}, {"title": "The Complete Node.js Developer Course", "provider": "Udemy"}],
        "duration": "2–3 weeks",
        "default_priority": "high",
    },
    "Express.js": {
        "category": "Backend & Frameworks",
        "aliases": ["express", "express.js", "expressjs"],
        "why": "Express is the minimalist, flexible de-facto web application framework for Node.js backends.",
        "topics": ["Middleware pipelines", "Routing and route parameters", "Error-handling middleware", "CORS and JWT authentication"],
        "resources": [{"title": "Express Getting Started Guide", "provider": "expressjs.com"}],
        "duration": "1 week",
        "default_priority": "high",
    },
    "Django": {
        "category": "Backend & Frameworks",
        "aliases": ["django", "django rest framework", "drf"],
        "why": "Django is Python's batteries-included framework delivering ORM, admin panel, authentication, and security out-of-the-box.",
        "topics": ["MVT Architecture & URLs", "Django ORM and Migrations", "Django REST Framework (DRF) APIs", "Authentication and User models"],
        "resources": [{"title": "Official Django Tutorial", "provider": "djangoproject.com"}, {"title": "Django for Beginners", "provider": "William Vincent"}],
        "duration": "2–3 weeks",
        "default_priority": "high",
    },
    "Flask": {
        "category": "Backend & Frameworks",
        "aliases": ["flask"],
        "why": "Flask is a lightweight, modular Python microframework ideal for microservices, machine learning APIs, and rapid prototyping.",
        "topics": ["Blueprints and Application factories", "Routing and Request/Response lifecycle", "CORS, validation and error handling", "SQLAlchemy ORM integration"],
        "resources": [{"title": "Flask Mega-Tutorial", "provider": "Miguel Grinberg"}, {"title": "Flask Official Documentation", "provider": "palletsprojects.com"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "FastAPI": {
        "category": "Backend & Frameworks",
        "aliases": ["fastapi", "fast api"],
        "why": "FastAPI is a modern, high-performance Python API framework featuring automatic OpenAPI documentation and Pydantic validation.",
        "topics": ["Type hints and Pydantic data models", "Async route handlers", "Dependency injection system", "Auto-generated Swagger/OpenAPI docs"],
        "resources": [{"title": "FastAPI Official Tutorial", "provider": "tiangolo.com"}, {"title": "Building APIs with FastAPI", "provider": "freeCodeCamp"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "Spring Boot": {
        "category": "Backend & Frameworks",
        "aliases": ["spring boot", "springboot", "spring framework"],
        "why": "Spring Boot is the standard framework for building robust, production-ready enterprise Java microservices.",
        "topics": ["Inversion of Control (IoC) & DI", "Spring Data JPA / Hibernate", "Spring Security and JWT", "Building REST controllers"],
        "resources": [{"title": "Spring Quickstart Guide", "provider": "spring.io"}, {"title": "Spring Boot in Action", "provider": "Manning"}],
        "duration": "3–4 weeks",
        "default_priority": "high",
    },
    "REST API": {
        "category": "Backend & Frameworks",
        "aliases": ["rest", "restful", "rest api", "rest apis", "restful api"],
        "why": "REST is the ubiquitous architectural style for web service communication and client-server decoupling.",
        "topics": ["HTTP verbs (GET, POST, PUT, DELETE, PATCH)", "Status codes and standard error payloads", "Statelessness and resource URI design", "Pagination, filtering and rate limiting"],
        "resources": [{"title": "REST API Design Best Practices", "provider": "freeCodeCamp / Zapier"}],
        "duration": "1 week",
        "default_priority": "high",
    },
    "GraphQL": {
        "category": "Backend & Frameworks",
        "aliases": ["graphql", "apollo graphql"],
        "why": "GraphQL allows clients to request exactly the data they need, solving over-fetching and under-fetching.",
        "topics": ["Schemas, Types and Resolvers", "Queries and Mutations", "Apollo Client/Server", "DataLoader batching"],
        "resources": [{"title": "Introduction to GraphQL", "provider": "graphql.org"}, {"title": "Odyssey GraphQL Tutorials", "provider": "Apollo"}],
        "duration": "1–2 weeks",
        "default_priority": "medium",
    },

    # --- Databases & Storage ---
    "PostgreSQL": {
        "category": "Databases & Storage",
        "aliases": ["postgresql", "postgres", "psql"],
        "why": "PostgreSQL is the world's most advanced open-source relational database, renowned for reliability, ACID compliance, and rich JSON support.",
        "topics": ["Complex relational queries & indices (B-tree, GIN)", "JSONB queries and storage", "Transactions, locks, and concurrency", "Connection pooling (PgBouncer)"],
        "resources": [{"title": "PostgreSQL Tutorial", "provider": "postgresqltutorial.com"}, {"title": "PostgreSQL Documentation", "provider": "postgresql.org"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "MySQL": {
        "category": "Databases & Storage",
        "aliases": ["mysql"],
        "why": "MySQL is the most widely deployed open-source relational database powering huge swathes of web infrastructure.",
        "topics": ["Database administration and schema design", "InnoDB engine and transactions", "Query optimization and EXPLAIN plans", "Replication & backup"],
        "resources": [{"title": "MySQL Tutorial for Beginners", "provider": "mysqltutorial.org"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "MongoDB": {
        "category": "Databases & Storage",
        "aliases": ["mongodb", "mongo"],
        "why": "MongoDB is the preeminent document-oriented NoSQL database, offering schema flexibility for JSON-heavy workloads.",
        "topics": ["BSON document modeling", "CRUD operations and queries", "Aggregation pipeline framework", "Indexing and replica sets"],
        "resources": [{"title": "MongoDB University Courses", "provider": "learn.mongodb.com"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "Redis": {
        "category": "Databases & Storage",
        "aliases": ["redis"],
        "why": "Redis is an in-memory data store providing sub-millisecond latency for caching, session stores, and pub/sub messaging.",
        "topics": ["Data types (Strings, Hashes, Lists, Sets, Sorted Sets)", "Cache eviction policies and TTLs", "Pub/Sub and Redis Streams", "Distributed locking"],
        "resources": [{"title": "Redis University", "provider": "university.redis.com"}],
        "duration": "1 week",
        "default_priority": "medium",
    },
    "SQLite": {
        "category": "Databases & Storage",
        "aliases": ["sqlite", "sqlite3"],
        "why": "SQLite is a self-contained, serverless embedded database engine used widely in mobile apps, desktop tools, and local testing.",
        "topics": ["Embedded database setup", "ACID transactions and concurrency", "Database introspection and migrations"],
        "resources": [{"title": "SQLite Official Documentation", "provider": "sqlite.org"}],
        "duration": "1 week",
        "default_priority": "low",
    },

    # --- Cloud & DevOps ---
    "Docker": {
        "category": "Cloud & DevOps",
        "aliases": ["docker", "containerization", "dockerfile", "docker-compose"],
        "why": "Docker guarantees consistent runtime environments across development, testing, and production via isolated containers.",
        "topics": ["Dockerfiles and multi-stage builds", "Images, containers and registries", "Docker Compose multi-service stacks", "Volumes, networking, and security"],
        "resources": [{"title": "Docker for Beginners", "provider": "Docker Docs"}, {"title": "Docker Crash Course", "provider": "TechWorld with Nana"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "Kubernetes": {
        "category": "Cloud & DevOps",
        "aliases": ["kubernetes", "k8s"],
        "why": "Kubernetes is the gold standard for automating deployment, scaling, and operational management of containerized applications.",
        "topics": ["Pods, Deployments, and Services", "ConfigMaps and Secrets", "Ingress controllers & networking", "Horizontal Pod Autoscaling (HPA)"],
        "resources": [{"title": "Kubernetes Basics", "provider": "kubernetes.io"}, {"title": "Certified Kubernetes Administrator (CKA) prep", "provider": "Mumshad Mannambeth"}],
        "duration": "3–4 weeks",
        "default_priority": "medium",
    },
    "AWS": {
        "category": "Cloud & DevOps",
        "aliases": ["aws", "amazon web services", "ec2", "s3", "lambda"],
        "why": "Amazon Web Services is the market-leading public cloud provider offering hundreds of robust infrastructure services.",
        "topics": ["Core compute & storage (EC2, S3, IAM)", "Serverless architecture (Lambda, API Gateway)", "Relational databases (RDS, DynamoDB)", "VPC networking and security groups"],
        "resources": [{"title": "AWS Cloud Practitioner Essentials", "provider": "AWS Skill Builder"}, {"title": "AWS Certified Solutions Architect", "provider": "Stephane Maarek"}],
        "duration": "3–4 weeks",
        "default_priority": "high",
    },
    "CI/CD": {
        "category": "Cloud & DevOps",
        "aliases": ["ci/cd", "ci cd", "continuous integration", "continuous deployment", "github actions", "gitlab ci", "jenkins"],
        "why": "CI/CD automates test execution, linting, packaging, and zero-downtime deployment pipelines for modern software teams.",
        "topics": ["Automated test and lint workflows", "Pipeline triggers & environment secrets", "Deployment automation to staging/prod", "Artifact packaging and releases"],
        "resources": [{"title": "GitHub Actions Documentation", "provider": "GitHub Docs"}, {"title": "CI/CD Pipeline Best Practices", "provider": "GitLab"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "Linux": {
        "category": "Cloud & DevOps",
        "aliases": ["linux", "ubuntu", "bash", "shell scripting"],
        "why": "Linux is the operating system powering practically all production servers, cloud instances, and container systems.",
        "topics": ["Command line navigation & file permissions", "Process management & systemctl", "Shell scripting (Bash)", "SSH keys and server configuration"],
        "resources": [{"title": "Linux Journey", "provider": "linuxjourney.com"}, {"title": "The Linux Command Line Book", "provider": "William Shotts"}],
        "duration": "1–2 weeks",
        "default_priority": "medium",
    },
    "Git": {
        "category": "Cloud & DevOps",
        "aliases": ["git", "github", "gitlab", "version control"],
        "why": "Git is the indispensable version control tool for collaboration, branching strategies, and code traceability.",
        "topics": ["Commits, branching and merging", "Resolving merge conflicts", "Rebase, cherry-pick and interactive rebase", "Pull request reviews and Git workflows"],
        "resources": [{"title": "Pro Git Book", "provider": "git-scm.com"}, {"title": "Learn Git Branching", "provider": "learngitbranching.js.org"}],
        "duration": "1 week",
        "default_priority": "high",
    },

    # --- AI, Machine Learning & Data Science ---
    "Machine Learning": {
        "category": "AI & Data Science",
        "aliases": ["machine learning", "ml", "statistical learning"],
        "why": "Machine learning enables software to learn patterns from historical data to make predictive classifications and insights.",
        "topics": ["Supervised vs Unsupervised learning", "Model evaluation metrics (precision, recall, F1, ROC)", "Feature engineering and cross-validation", "Overfitting and regularization"],
        "resources": [{"title": "Machine Learning Specialization", "provider": "Andrew Ng / Coursera"}, {"title": "Hands-On Machine Learning", "provider": "Aurélien Géron"}],
        "duration": "3–4 weeks",
        "default_priority": "high",
    },
    "Deep Learning": {
        "category": "AI & Data Science",
        "aliases": ["deep learning", "neural networks", "dnn", "cnn", "rnn", "transformer"],
        "why": "Deep learning architectures power modern breakthroughs in vision, speech, generative models, and autonomous systems.",
        "topics": ["Feedforward neural networks & backpropagation", "Convolutional & Recurrent architectures", "Transformer architectures & self-attention", "Training stability & gradient descent"],
        "resources": [{"title": "Deep Learning Specialization", "provider": "DeepLearning.AI"}, {"title": "Fast.ai Practical Deep Learning", "provider": "fast.ai"}],
        "duration": "4–6 weeks",
        "default_priority": "medium",
    },
    "Natural Language Processing (NLP)": {
        "category": "AI & Data Science",
        "aliases": ["natural language processing", "nlp", "text processing", "text analysis"],
        "why": "NLP enables computer programs to comprehend, structure, categorize, and synthesize unstructured human language.",
        "topics": ["Tokenization, stemming & lemmatization", "TF-IDF and bag-of-words vectorization", "Word embeddings (Word2Vec, GloVe)", "Pretrained transformers (BERT, GPT)"],
        "resources": [{"title": "Hugging Face NLP Course", "provider": "Hugging Face"}, {"title": "CS224N: Natural Language Processing", "provider": "Stanford Online"}],
        "duration": "3–4 weeks",
        "default_priority": "high",
    },
    "PyTorch": {
        "category": "AI & Data Science",
        "aliases": ["pytorch", "torch"],
        "why": "PyTorch is the premier deep learning framework in academic research and modern production AI engineering.",
        "topics": ["Tensors and autograd mechanics", "nn.Module and custom training loops", "DataLoader & Dataset abstractions", "Model export and inference"],
        "resources": [{"title": "Deep Learning with PyTorch: A 60 Minute Blitz", "provider": "pytorch.org"}, {"title": "PyTorch for Deep Learning Bootcamp", "provider": "freeCodeCamp"}],
        "duration": "2–3 weeks",
        "default_priority": "medium",
    },
    "TensorFlow": {
        "category": "AI & Data Science",
        "aliases": ["tensorflow", "tf", "keras"],
        "why": "TensorFlow is Google's comprehensive platform for end-to-end machine learning and edge deployment.",
        "topics": ["Keras Sequential & Functional APIs", "TensorFlow Datasets & preprocessing layers", "TensorBoard visualization", "Model deployment (TF Serving)"],
        "resources": [{"title": "TensorFlow Developer Certificate Guide", "provider": "Coursera"}],
        "duration": "2–3 weeks",
        "default_priority": "medium",
    },
    "Scikit-learn": {
        "category": "AI & Data Science",
        "aliases": ["scikit-learn", "sklearn", "scikit learn"],
        "why": "Scikit-learn is the foundational Python library for classical machine learning algorithms, pipelines, and evaluation.",
        "topics": ["Classifiers, regressors & clustering", "Pipeline and ColumnTransformer", "Cross-validation and GridSearchCV", "Model persistence (Joblib)"],
        "resources": [{"title": "Scikit-learn User Guide & Tutorials", "provider": "scikit-learn.org"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "Pandas": {
        "category": "AI & Data Science",
        "aliases": ["pandas"],
        "why": "Pandas provides high-performance data manipulation structures (DataFrames) essential for exploratory data analysis.",
        "topics": ["DataFrame indexing, filtering & slicing", "Handling missing values and data types", "GroupBy aggregations and pivot tables", "Merging, joining and reshaping"],
        "resources": [{"title": "10 Minutes to pandas", "provider": "pandas.pydata.org"}, {"title": "Data Analysis with Python", "provider": "freeCodeCamp"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },
    "NumPy": {
        "category": "AI & Data Science",
        "aliases": ["numpy"],
        "why": "NumPy provides the fundamental N-dimensional array objects and mathematical operations powering scientific Python.",
        "topics": ["N-dimensional arrays & broadcasting", "Vectorized array calculations", "Linear algebra and statistical functions"],
        "resources": [{"title": "NumPy Quickstart", "provider": "numpy.org"}],
        "duration": "1 week",
        "default_priority": "medium",
    },

    # --- Testing & Quality Assurance ---
    "Unit Testing": {
        "category": "Testing & QA",
        "aliases": ["unit testing", "unit tests", "testing", "test driven development", "tdd", "pytest", "jest", "junit"],
        "why": "Automated testing verifies code correctness, prevents regression bugs, and allows confident refactoring.",
        "topics": ["Writing test assertions and mocks", "Test-driven development (TDD) workflow", "Test coverage reports", "Integration vs Unit testing"],
        "resources": [{"title": "Modern Testing Practices", "provider": "Martin Fowler Articles"}, {"title": "Test-Driven Development by Example", "provider": "Kent Beck"}],
        "duration": "1–2 weeks",
        "default_priority": "high",
    },

    # --- Methodologies & Architecture ---
    "Agile": {
        "category": "Methodologies & Architecture",
        "aliases": ["agile", "scrum", "kanban", "sprints"],
        "why": "Agile methodologies facilitate continuous software iteration, team transparency, and rapid delivery.",
        "topics": ["Scrum ceremonies (standup, sprint planning, retros)", "User stories and acceptance criteria", "Kanban boards and WIP limits"],
        "resources": [{"title": "Agile Manifesto & Principles", "provider": "agilemanifesto.org"}],
        "duration": "1 week",
        "default_priority": "low",
    },
    "System Design": {
        "category": "Methodologies & Architecture",
        "aliases": ["system design", "distributed systems", "microservices", "scalability", "high availability"],
        "why": "System design skills allow engineers to architect scalable, resilient, fault-tolerant software systems.",
        "topics": ["Load balancing and reverse proxies", "Caching strategies and database replication", "Message queues (RabbitMQ, Kafka)", "CAP theorem and consistency models"],
        "resources": [{"title": "System Design Primer", "provider": "Donne Martin (GitHub)"}, {"title": "Designing Data-Intensive Applications", "provider": "Martin Kleppmann"}],
        "duration": "3–4 weeks",
        "default_priority": "high",
    },

    # --- Soft & Professional Skills ---
    "Problem Solving": {
        "category": "Soft Skills",
        "aliases": ["problem solving", "analytical thinking", "debugging"],
        "why": "Analytical problem-solving drives root cause diagnosis, efficient algorithm selection, and pragmatic trade-offs.",
        "topics": ["Systematic debugging methodologies", "Algorithm complexity analysis (Big-O)", "Requirements breakdown"],
        "resources": [{"title": "How to Solve It", "provider": "George Pólya"}],
        "duration": "Continuous",
        "default_priority": "medium",
    },
    "Communication": {
        "category": "Soft Skills",
        "aliases": ["communication", "technical communication", "collaboration", "cross-functional"],
        "why": "Clear technical communication aligns developers, product managers, designers, and business stakeholders.",
        "topics": ["Technical documentation and RFCs", "Effective code reviews", "Presenting technical designs"],
        "resources": [{"title": "Technical Writing Courses", "provider": "Google Developers"}],
        "duration": "Continuous",
        "default_priority": "medium",
    },
    "Leadership": {
        "category": "Soft Skills",
        "aliases": ["leadership", "mentorship", "mentoring", "team lead"],
        "why": "Technical leadership elevates team velocity through mentorship, architectural vision, and constructive feedback.",
        "topics": ["Mentoring junior developers", "Leading project initiatives", "Conducting architectural reviews"],
        "resources": [{"title": "The Manager's Path", "provider": "Camille Fournier"}],
        "duration": "Continuous",
        "default_priority": "low",
    },
}

# Compile regular expressions for skill alias matching with boundary guards
def _compile_skill_patterns() -> Dict[str, List[re.Pattern]]:
    patterns: Dict[str, List[re.Pattern]] = {}
    for skill_name, info in SKILL_TAXONOMY.items():
        pat_list = []
        for alias in info["aliases"]:
            # Protect special chars like +, #, .
            escaped = re.escape(alias)
            # When alias starts/ends with alphanumeric, enforce boundary
            lead_b = r"(?:\b|^)" if re.match(r"^\w", alias) else r""
            trail_b = r"(?:\b|$)" if re.match(r"\w$", alias) else r""
            # Special case for C++ / C# where trailing boundary might behave differently
            if alias in ("c++", "cpp"):
                pattern = re.compile(r"(?:^|[^\w])(c\+\+|cpp)(?:[^\w+]|$)", re.IGNORECASE)
            elif alias in ("c#", "csharp"):
                pattern = re.compile(r"(?:^|[^\w])(c\#|csharp)(?:[^\w#]|$)", re.IGNORECASE)
            elif alias == "c":
                pattern = re.compile(r"(?:^|[^\w])(c\s+programming|c\s+language)(?:[^\w]|$)", re.IGNORECASE)
            elif alias == "r":
                pattern = re.compile(r"(?:^|[^\w])(r\s+programming|r\s+language)(?:[^\w]|$)", re.IGNORECASE)
            else:
                pattern = re.compile(f"{lead_b}{escaped}{trail_b}", re.IGNORECASE)
            pat_list.append(pattern)
        patterns[skill_name] = pat_list
    return patterns


COMPILED_PATTERNS = _compile_skill_patterns()


def extract_skills_from_text(text: str) -> Set[str]:
    """Find all taxonomy skills present in the given text."""
    if not text:
        return set()
    found = set()
    for skill_name, patterns in COMPILED_PATTERNS.items():
        for pat in patterns:
            if pat.search(text):
                found.add(skill_name)
                break
    return found


def calculate_text_similarity(resume_text: str, jd_text: str) -> float:
    """Calculate TF-IDF vector cosine similarity between resume and job description.
    
    Returns a score from 0.0 to 100.0.
    """
    if not resume_text.strip() or not jd_text.strip():
        return 0.0

    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
            max_features=5000,
        )
        tfidf_matrix = vectorizer.fit_transform([resume_text, jd_text])
        sim = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
        # Bounded between 0 and 100 with 1 decimal precision
        return round(float(np.clip(sim * 100.0, 0.0, 100.0)), 1)
    except Exception:
        # Fallback if vocabulary is completely empty or edge case
        return 0.0


def check_experience_indicators(text: str) -> List[Dict[str, Any]]:
    """Scan resume text for indicators of experience, education, and project work."""
    indicators = [
        {
            "label": "Education / Degree mentioned (B.S., M.S., B.Tech, Computer Science)",
            "pattern": re.compile(r"\b(bachelor|master|b\.s|m\.s|b\.tech|m\.tech|phd|degree|computer science|engineering)\b", re.IGNORECASE),
        },
        {
            "label": "Professional work experience or tenure indicated",
            "pattern": re.compile(r"\b(\d+\+?\s*(?:years?|yrs?)|experience|senior|lead|engineer|developer|intern|associate)\b", re.IGNORECASE),
        },
        {
            "label": "Project portfolio or version control (GitHub, GitLab, Portfolio, Live demo)",
            "pattern": re.compile(r"\b(github\.com|gitlab\.com|portfolio|project|projects|open-source|deployed)\b", re.IGNORECASE),
        },
        {
            "label": "API, backend architecture or service engineering",
            "pattern": re.compile(r"\b(api|apis|rest|microservice|database|backend|endpoint|crud|sql)\b", re.IGNORECASE),
        },
        {
            "label": "Automated testing, quality assurance or CI/CD practices",
            "pattern": re.compile(r"\b(test|testing|unit test|jest|pytest|ci/cd|pipeline|junit|cypress)\b", re.IGNORECASE),
        },
        {
            "label": "Team collaboration, Agile, or code review experience",
            "pattern": re.compile(r"\b(agile|scrum|cross-functional|code review|team|collaborat|jira)\b", re.IGNORECASE),
        },
    ]

    results = []
    for item in indicators:
        found = bool(item["pattern"].search(text))
        results.append({"label": item["label"], "found": found})
    return results


def build_personalized_roadmap(missing_skills: List[str], jd_text: str) -> List[Dict[str, Any]]:
    """Generate prioritized, structured learning modules for each missing skill."""
    roadmap = []
    for skill in missing_skills:
        info = SKILL_TAXONOMY.get(skill)
        if not info:
            continue

        # Determine priority: if the skill appears multiple times in JD, elevate to high
        jd_lower = jd_text.lower()
        alias_count = sum(jd_lower.count(a.lower()) for a in info["aliases"])
        if alias_count >= 2 or info.get("default_priority") == "high":
            priority = "high"
        elif info.get("default_priority") == "medium":
            priority = "medium"
        else:
            priority = "low"

        roadmap.append(
            {
                "skill": skill,
                "priority": priority,
                "why": info["why"],
                "topics": info["topics"],
                "resources": info["resources"],
                "duration": info["duration"],
            }
        )

    # Sort roadmap: high priority first, then medium, then low
    priority_order = {"high": 0, "medium": 1, "low": 2}
    roadmap.sort(key=lambda x: (priority_order.get(x["priority"], 3), x["skill"]))
    return roadmap


def generate_strengths_and_suggestions(
    matching_skills: List[str],
    missing_skills: List[str],
    additional_skills: List[str],
    similarity_score: float,
    skill_match_score: float,
    skills_by_category: Dict[str, List[str]],
) -> Tuple[List[str], List[str]]:
    """Synthesize human-readable strengths and actionable suggestions based on actual results."""
    strengths = []
    suggestions = []

    # Strengths
    if skill_match_score >= 70:
        strengths.append(f"Strong overall skill alignment: matches {len(matching_skills)} of the role's required skills ({skill_match_score:.0f}% match).")
    elif len(matching_skills) > 0:
        strengths.append(f"Direct match on key core requirements: {', '.join(matching_skills[:5])}.")

    # Highlight strongest categories
    for cat, skills in skills_by_category.items():
        if len(skills) >= 2:
            strengths.append(f"Demonstrated depth in {cat} ({', '.join(skills[:4])}).")

    if similarity_score >= 45:
        strengths.append(f"High resume terminology and semantic relevance with the job description (text similarity: {similarity_score:.1f}%).")

    if additional_skills:
        strengths.append(f"Broad technical repertoire: offers {len(additional_skills)} valuable additional skills beyond the role's baseline requirements (e.g., {', '.join(additional_skills[:4])}).")

    if not strengths:
        strengths.append("Foundational technical background with transferable engineering skills.")

    # Suggestions
    if missing_skills:
        high_missing = missing_skills[:4]
        suggestions.append(f"Prioritize closing the top skill gaps identified for this role: {', '.join(high_missing)}.")
        suggestions.append("Tailor your resume project descriptions to explicitly demonstrate hands-on application of these required technologies.")

    if similarity_score < 40:
        suggestions.append("Mirror key industry phrases, domain methodologies, and deliverables mentioned in the job description to improve automated ATS parsing.")

    if skill_match_score < 50:
        suggestions.append("Consider building a targeted capstone project that integrates the primary missing requirements to demonstrate practical competency.")

    suggestions.append("Include quantifiable achievements (e.g., performance gains, user metrics, test coverage) alongside your technical skill listings.")

    return strengths, suggestions


def analyze_resume_and_job(
    resume_text: str,
    jd_text: str,
    job_title: str = "",
    company: str = "",
    resume_filename: str = "resume",
) -> Dict[str, Any]:
    """Execute the full NLP gap analysis between resume and job description."""
    import uuid

    # 1. Extract skills from both texts
    resume_skills = extract_skills_from_text(resume_text)
    jd_skills = extract_skills_from_text(jd_text)

    # 2. Compare skills
    matching_skills = sorted(list(resume_skills.intersection(jd_skills)))
    missing_skills = sorted(list(jd_skills.difference(resume_skills)))
    additional_skills = sorted(list(resume_skills.difference(jd_skills)))

    # 3. Group resume skills by category
    skills_by_category: Dict[str, List[str]] = {}
    for s in sorted(list(resume_skills)):
        cat = SKILL_TAXONOMY.get(s, {}).get("category", "Other")
        skills_by_category.setdefault(cat, []).append(s)

    # 4. Calculate Scores
    # Text similarity (TF-IDF Cosine Similarity)
    similarity_score = calculate_text_similarity(resume_text, jd_text)

    # Skill match score: percentage of required skills covered
    if len(jd_skills) > 0:
        skill_match_score = round((len(matching_skills) / len(jd_skills)) * 100.0, 1)
    else:
        # If the job description did not explicitly name any taxonomy skills,
        # base match on text similarity
        skill_match_score = round(similarity_score, 1)

    # Overall compatibility score: balanced blend (65% skills, 35% text similarity)
    overall_score = round(0.65 * skill_match_score + 0.35 * similarity_score, 1)
    overall_score = float(np.clip(overall_score, 0.0, 100.0))

    # 5. Experience Indicators
    experience_indicators = check_experience_indicators(resume_text)

    # 6. Personalized Learning Roadmap for missing skills
    roadmap = build_personalized_roadmap(missing_skills, jd_text)

    # Important missing (top high priority items)
    important_missing = [r["skill"] for r in roadmap if r["priority"] == "high"]
    if not important_missing and missing_skills:
        important_missing = missing_skills[:3]

    # 7. Strengths & Suggestions
    strengths, suggestions = generate_strengths_and_suggestions(
        matching_skills,
        missing_skills,
        additional_skills,
        similarity_score,
        skill_match_score,
        skills_by_category,
    )

    # 8. Resume Summary
    total_found = len(resume_skills)
    top_matched = matching_skills[:3]
    resume_summary = (
        f"Resume contains {total_found} recognized technical and professional skills. "
        f"Matches {len(matching_skills)} of {len(jd_skills)} skills requested for {job_title or 'the target role'}."
    )

    return {
        "id": uuid.uuid4().hex,
        "job_title": job_title,
        "company": company,
        "resume_filename": resume_filename,
        "resume_summary": resume_summary,
        "job_description": jd_text,
        "similarity_score": similarity_score,
        "skill_match_score": skill_match_score,
        "overall_score": overall_score,
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "additional_skills": additional_skills,
        "skills_by_category": skills_by_category,
        "strengths": strengths,
        "suggestions": suggestions,
        "experience_indicators": experience_indicators,
        "important_missing": important_missing,
        "roadmap": roadmap,
    }
