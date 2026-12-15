pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '15'))
    }

    environment {
        IMAGE_VERSION  = "v2.1.${BUILD_NUMBER}"
        BACKEND_IMAGE  = "ghcr.io/vedanth-js/ai-ats-api"
        FRONTEND_IMAGE = "ghcr.io/vedanth-js/ai-ats-frontend"
        APP_ENV        = "test"
        DATABASE_URL   = "sqlite+aiosqlite:///:memory:"
        SECRET_KEY     = "ci-jenkins-test-secret-key-min-32-chars"
        GOOGLE_API_KEY = ""
        PYTHONPATH     = ".;backend"
    }

    stages {
        stage('1. Checkout Source Code') {
            steps {
                checkout scm
                script {
                    if (!isUnix()) {
                        bat 'git config --global --add safe.directory "%WORKSPACE%" >nul 2>&1 || exit /b 0'
                    }
                }
                echo "Checked out commit ${env.GIT_COMMIT} on branch ${env.BRANCH_NAME ?: env.GIT_BRANCH ?: 'main'}"
            }
        }

        stage('2. Backend Automated Tests (Pytest)') {
            steps {
                script {
                    if (isUnix()) {
                        sh '''
                            set -e
                            python3 -m venv .venv
                            .venv/bin/pip install --upgrade pip
                            grep -a -vE "torch|spacy|sentence-transformers" backend/requirements.txt > req_ci.txt
                            .venv/bin/pip install -r req_ci.txt pytest pytest-asyncio
                            PYTHONPATH=.:backend .venv/bin/pytest backend/tests/test_ci_unit.py -v --junitxml=backend/test-results.xml
                        '''
                    } else {
                        bat '''
                            @echo off
                            setlocal EnableDelayedExpansion
                            set "PYTHON_BIN="
                            set "PYTHON_ARG="

                            py -3 --version >nul 2>&1
                            if not errorlevel 1 (
                                set "PYTHON_BIN=py"
                                set "PYTHON_ARG=-3"
                            )

                            if not defined PYTHON_BIN (
                                for /f "delims=" %%P in ('where python 2^>nul') do (
                                    echo "%%P" | findstr /I "WindowsApps" >nul
                                    if errorlevel 1 (
                                        "%%P" --version >nul 2>&1
                                        if not errorlevel 1 if not defined PYTHON_BIN set "PYTHON_BIN=%%P"
                                    )
                                )
                            )

                            if not defined PYTHON_BIN (
                                for /d %%D in ("%LOCALAPPDATA%\\Programs\\Python\\Python3*" "C:\\Python3*" "C:\\Program Files\\Python3*") do (
                                    if exist "%%~D\\python.exe" (
                                        "%%~D\\python.exe" --version >nul 2>&1
                                        if not errorlevel 1 if not defined PYTHON_BIN set "PYTHON_BIN=%%~D\\python.exe"
                                    )
                                )
                            )

                            if not defined PYTHON_BIN (
                                for /d %%U in ("C:\\Users\\*") do (
                                    for /d %%D in ("%%~U\\AppData\\Local\\Programs\\Python\\Python3*") do (
                                        if exist "%%~D\\python.exe" (
                                            "%%~D\\python.exe" --version >nul 2>&1
                                            if not errorlevel 1 if not defined PYTHON_BIN set "PYTHON_BIN=%%~D\\python.exe"
                                        )
                                    )
                                )
                            )

                            if not defined PYTHON_BIN (
                                echo ERROR: Python 3 executable not found on Windows host.
                                exit /b 1
                            )

                            echo Using Python: "!PYTHON_BIN!" !PYTHON_ARG!
                            "!PYTHON_BIN!" !PYTHON_ARG! --version
                            if errorlevel 1 exit /b %errorlevel%

                            if not exist .venv (
                                "!PYTHON_BIN!" !PYTHON_ARG! -m venv --system-site-packages .venv
                                if errorlevel 1 exit /b !errorlevel!
                            )

                            if not exist ".venv\\Scripts\\python.exe" (
                                echo ERROR: Virtual environment creation failed - missing .venv\\Scripts\\python.exe
                                exit /b 1
                            )

                            .venv\\Scripts\\python.exe -c "import pytest, pydantic, rapidfuzz" >nul 2>&1
                            if errorlevel 1 (
                                call .venv\\Scripts\\python.exe -m pip install --upgrade pip
                                if errorlevel 1 exit /b !errorlevel!
                                call .venv\\Scripts\\pip.exe install fastapi uvicorn pydantic-settings rapidfuzz pytest pytest-asyncio httpx aiosqlite sqlalchemy PyJWT bcrypt pymupdf python-docx openpyxl
                                if errorlevel 1 exit /b !errorlevel!
                            )

                            set "PYTHONPATH=.;backend"
                            .venv\\Scripts\\python.exe -m pytest backend\\tests\\test_ci_unit.py -v --junitxml=backend\\test-results.xml
                            if errorlevel 1 exit /b !errorlevel!
                        '''
                    }
                }
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'backend/test-results.xml'
                }
            }
        }

        stage('3. Frontend Production Build (Vite)') {
            steps {
                script {
                    if (isUnix()) {
                        sh 'npm install && npm run build'
                    } else {
                        bat '''
                            @echo off
                            where npm >nul 2>&1
                            if errorlevel 1 if exist "C:\\Program Files\\nodejs\\npm.cmd" set "PATH=C:\\Program Files\\nodejs;%PATH%"
                            call npm.cmd --version
                            if errorlevel 1 exit /b %errorlevel%
                            call npm.cmd install
                            if errorlevel 1 exit /b %errorlevel%
                            call npm.cmd run build
                            if errorlevel 1 exit /b %errorlevel%
                        '''
                    }
                }
            }
        }

        stage('4. Docker Build & Versioned Tagging') {
            steps {
                script {
                    if (isUnix()) {
                        sh """
                            docker build -t ${BACKEND_IMAGE}:${IMAGE_VERSION} -t ${BACKEND_IMAGE}:latest ./backend
                            docker build -f frontend/Dockerfile.prod -t ${FRONTEND_IMAGE}:${IMAGE_VERSION} -t ${FRONTEND_IMAGE}:latest ./frontend
                        """
                    } else {
                        bat '''
                            @echo off
                            where docker >nul 2>&1
                            if errorlevel 1 if exist "C:\\Program Files\\Docker\\Docker\\resources\\bin\\docker.exe" set "PATH=C:\\Program Files\\Docker\\Docker\\resources\\bin;%PATH%"
                            docker --version
                            if errorlevel 1 exit /b %errorlevel%
                            docker info >nul 2>&1
                            if errorlevel 1 (
                                echo ERROR: Docker daemon is not accessible to the Jenkins service user.
                                exit /b 1
                            )
                            docker build -t %BACKEND_IMAGE%:%IMAGE_VERSION% -t %BACKEND_IMAGE%:latest ./backend
                            if errorlevel 1 exit /b %errorlevel%
                            docker build -f frontend/Dockerfile.prod -t %FRONTEND_IMAGE%:%IMAGE_VERSION% -t %FRONTEND_IMAGE%:latest ./frontend
                            if errorlevel 1 exit /b %errorlevel%
                        '''
                    }
                }
            }
        }

        stage('5. Deploy Prebuilt to Vercel Production') {
            when {
                branch 'main'
            }
            steps {
                withCredentials([
                    string(credentialsId: 'VERCEL_TOKEN', variable: 'VERCEL_TOKEN'),
                    string(credentialsId: 'VERCEL_ORG_ID', variable: 'VERCEL_ORG_ID'),
                    string(credentialsId: 'VERCEL_PROJECT_ID', variable: 'VERCEL_PROJECT_ID')
                ]) {
                    script {
                        if (isUnix()) {
                            sh '''
                                set -e
                                npm install -g vercel@65.17.0
                                vercel pull --yes --environment=production --token="$VERCEL_TOKEN"
                                vercel build --prod --token="$VERCEL_TOKEN"
                                vercel deploy --prebuilt --prod --yes --token="$VERCEL_TOKEN"
                            '''
                        } else {
                            bat '''
                                @echo off
                                where npm >nul 2>&1
                                if errorlevel 1 if exist "C:\\Program Files\\nodejs\\npm.cmd" set "PATH=C:\\Program Files\\nodejs;%PATH%"
                                set "PATH=%APPDATA%\\npm;%PATH%"
                                call npm.cmd install -g vercel@65.17.0
                                if errorlevel 1 exit /b %errorlevel%
                                call vercel.cmd pull --yes --environment=production --token=%VERCEL_TOKEN%
                                if errorlevel 1 exit /b %errorlevel%
                                call vercel.cmd build --prod --token=%VERCEL_TOKEN%
                                if errorlevel 1 exit /b %errorlevel%
                                call vercel.cmd deploy --prebuilt --prod --yes --token=%VERCEL_TOKEN%
                                if errorlevel 1 exit /b %errorlevel%
                            '''
                        }
                    }
                }
            }
        }
    }

    post {
        success {
            echo "CI/CD Pipeline PASSED! Version ${IMAGE_VERSION} tested, containerized, and verified."
        }
        failure {
            echo "CI/CD Pipeline FAILED! Check test or build stage logs."
        }
        always {
            cleanWs(deleteDirs: true, disableDeferredWipeout: true, notFailBuild: true)
        }
    }
}
