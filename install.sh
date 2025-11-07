#!/bin/bash

# 🚀 n8n YouTube Video Generator System - Installation Script
# Version: 4.0.0
# This script installs the complete system with all dependencies

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="n8n-YouTube-Video-Generator-system"
PYTHON_VERSION="3.9"
NODE_VERSION="16"
INSTALL_DIR="$HOME/$PROJECT_NAME"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
check_root() {
    if [[ $EUID -eq 0 ]]; then
        log_error "This script should not be run as root for security reasons."
        exit 1
    fi
}

# Detect operating system
detect_os() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        OS="linux"
        if command -v apt-get >/dev/null 2>&1; then
            DISTRO="debian"
        elif command -v yum >/dev/null 2>&1; then
            DISTRO="redhat"
        elif command -v dnf >/dev/null 2>&1; then
            DISTRO="fedora"
        else
            log_error "Unsupported Linux distribution"
            exit 1
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        OS="macos"
        DISTRO="macos"
    elif [[ "$OSTYPE" == "cygwin" ]] || [[ "$OSTYPE" == "msys" ]] || [[ "$OSTYPE" == "win32" ]]; then
        OS="windows"
        log_warning "Windows detected. Please run the PowerShell install script instead."
        exit 1
    else
        log_error "Unsupported operating system: $OSTYPE"
        exit 1
    fi

    log_info "Detected OS: $OS ($DISTRO)"
}

# Check system requirements
check_requirements() {
    log_info "Checking system requirements..."

    # Check Python
    if command -v python3 >/dev/null 2>&1; then
        PYTHON_INSTALLED=$(python3 --version 2>&1 | awk '{print $2}')
        log_success "Python found: $PYTHON_INSTALLED"

        # Check version
        PYTHON_MAJOR=$(echo $PYTHON_INSTALLED | cut -d. -f1)
        PYTHON_MINOR=$(echo $PYTHON_INSTALLED | cut -d. -f2)

        if [[ $PYTHON_MAJOR -lt 3 ]] || [[ $PYTHON_MAJOR -eq 3 && $PYTHON_MINOR -lt 9 ]]; then
            log_error "Python 3.9+ is required. Found: $PYTHON_INSTALLED"
            exit 1
        fi
    else
        log_error "Python 3 is not installed. Please install Python 3.9+ first."
        exit 1
    fi

    # Check Node.js
    if command -v node >/dev/null 2>&1; then
        NODE_INSTALLED=$(node --version)
        log_success "Node.js found: $NODE_INSTALLED"

        # Check version
        NODE_MAJOR=$(echo $NODE_INSTALLED | sed 's/v//' | cut -d. -f1)

        if [[ $NODE_MAJOR -lt 16 ]]; then
            log_error "Node.js 16+ is required. Found: $NODE_INSTALLED"
            exit 1
        fi
    else
        log_warning "Node.js is not installed. Installing Node.js..."
        install_nodejs
    fi

    # Check Git
    if command -v git >/dev/null 2>&1; then
        log_success "Git found: $(git --version)"
    else
        log_error "Git is not installed. Please install Git first."
        exit 1
    fi

    # Check FFmpeg
    if command -v ffmpeg >/dev/null 2>&1; then
        log_success "FFmpeg found: $(ffmpeg -version | head -n1)"
    else
        log_warning "FFmpeg is not installed. Installing FFmpeg..."
        install_ffmpeg
    fi

    # Check Docker (optional)
    if command -v docker >/dev/null 2>&1; then
        log_success "Docker found: $(docker --version)"
        DOCKER_AVAILABLE=true
    else
        log_warning "Docker is not installed. Docker is optional but recommended."
        DOCKER_AVAILABLE=false
    fi
}

# Install Node.js
install_nodejs() {
    log_info "Installing Node.js $NODE_VERSION..."

    if [[ "$OS" == "linux" ]]; then
        if [[ "$DISTRO" == "debian" ]]; then
            # Install Node.js for Debian/Ubuntu
            curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
            sudo apt-get install -y nodejs
        elif [[ "$DISTRO" == "redhat" ]] || [[ "$DISTRO" == "fedora" ]]; then
            # Install Node.js for RHEL/Fedora
            curl -fsSL https://rpm.nodesource.com/setup_18.x | sudo bash -
            if [[ "$DISTRO" == "fedora" ]]; then
                sudo dnf install -y nodejs
            else
                sudo yum install -y nodejs
            fi
        fi
    elif [[ "$OS" == "macos" ]]; then
        # Install Node.js for macOS using Homebrew
        if command -v brew >/dev/null 2>&1; then
            brew install node
        else
            log_error "Homebrew is not installed. Please install Homebrew first."
            exit 1
        fi
    fi

    log_success "Node.js installed successfully"
}

# Install FFmpeg
install_ffmpeg() {
    log_info "Installing FFmpeg..."

    if [[ "$OS" == "linux" ]]; then
        if [[ "$DISTRO" == "debian" ]]; then
            sudo apt-get update
            sudo apt-get install -y ffmpeg
        elif [[ "$DISTRO" == "redhat" ]] || [[ "$DISTRO" == "fedora" ]]; then
            if command -v dnf >/dev/null 2>&1; then
                sudo dnf install -y ffmpeg
            else
                sudo yum install -y epel-release
                sudo yum install -y ffmpeg
            fi
        fi
    elif [[ "$OS" == "macos" ]]; then
        if command -v brew >/dev/null 2>&1; then
            brew install ffmpeg
        else
            log_error "Homebrew is not installed. Please install Homebrew first."
            exit 1
        fi
    fi

    log_success "FFmpeg installed successfully"
}

# Clone repository
clone_repository() {
    log_info "Cloning repository..."

    if [[ -d "$INSTALL_DIR" ]]; then
        log_warning "Directory $INSTALL_DIR already exists. Updating..."
        cd "$INSTALL_DIR"
        git pull origin main
    else
        git clone https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system.git "$INSTALL_DIR"
        cd "$INSTALL_DIR"
    fi

    log_success "Repository cloned/updated successfully"
}

# Setup Python environment
setup_python_env() {
    log_info "Setting up Python environment..."

    # Create virtual environment
    if [[ ! -d "venv" ]]; then
        python3 -m venv venv
        log_success "Virtual environment created"
    else
        log_info "Virtual environment already exists"
    fi

    # Activate virtual environment
    source venv/bin/activate

    # Upgrade pip
    pip install --upgrade pip

    # Install requirements
    log_info "Installing Python dependencies..."
    pip install -r requirements.txt
    pip install -r requirements-phase4.txt

    log_success "Python dependencies installed"
}

# Setup Node.js dependencies
setup_node_env() {
    log_info "Setting up Node.js environment..."

    # Install n8n globally
    npm install -g n8n

    log_success "n8n installed globally"
}

# Setup configuration
setup_config() {
    log_info "Setting up configuration..."

    # Copy environment file if it doesn't exist
    if [[ ! -f ".env" ]]; then
        cp .env.example .env
        log_success "Environment file created"
        log_warning "Please edit .env file with your API keys and configuration"
    else
        log_info "Environment file already exists"
    fi

    # Create necessary directories
    mkdir -p data/{videos,audio,temp,profiles}
    mkdir -p logs/{application,performance,errors}
    mkdir -p config
    mkdir -p backups
    mkdir -p outputs/{videos,audio,thumbnails}

    log_success "Directory structure created"
}

# Initialize database
init_database() {
    log_info "Initializing database..."

    # Activate virtual environment
    source venv/bin/activate

    # Run database initialization
    if [[ -f "scripts/init_database.py" ]]; then
        python scripts/init_database.py
        log_success "Database initialized"
    else
        log_warning "Database initialization script not found"
    fi
}

# Run tests
run_tests() {
    log_info "Running system tests..."

    # Activate virtual environment
    source venv/bin/activate

    # Run comprehensive test suite
    if [[ -f "scripts/test-phase4-complete.py" ]]; then
        python scripts/test-phase4-complete.py
        log_success "System tests completed"
    else
        log_warning "Test script not found, skipping tests"
    fi
}

# Setup Docker (optional)
setup_docker() {
    if [[ "$DOCKER_AVAILABLE" == true ]]; then
        log_info "Setting up Docker environment..."

        # Build Docker image
        docker build -t youtube-generator:latest .

        log_success "Docker image built"

        # Ask if user wants to run with Docker
        read -p "Do you want to start the application with Docker? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            log_info "Starting application with Docker Compose..."
            docker-compose up -d
            log_success "Application started with Docker"
            log_info "Dashboard: http://localhost:8000"
            log_info "n8n: http://localhost:5678"
            return
        fi
    fi
}

# Create systemd service (Linux only)
create_systemd_service() {
    if [[ "$OS" == "linux" ]]; then
        log_info "Creating systemd service..."

        SERVICE_CONTENT="[Unit]
Description=n8n YouTube Video Generator
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$INSTALL_DIR
Environment=PATH=$INSTALL_DIR/venv/bin
ExecStart=$INSTALL_DIR/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target"

        echo "$SERVICE_CONTENT" | sudo tee /etc/systemd/system/youtube-generator.service >/dev/null
        sudo systemctl daemon-reload
        sudo systemctl enable youtube-generator

        log_success "Systemd service created"
        log_info "Start service: sudo systemctl start youtube-generator"
        log_info "Check status: sudo systemctl status youtube-generator"
    fi
}

# Print next steps
print_next_steps() {
    log_success "Installation completed successfully!"
    echo
    echo "🎉 Next Steps:"
    echo
    echo "1. Configure your API keys:"
    echo "   Edit $INSTALL_DIR/.env file and add your API keys"
    echo
    echo "2. Start the application:"

    if [[ "$DOCKER_AVAILABLE" == true ]]; then
        echo "   With Docker: cd $INSTALL_DIR && docker-compose up -d"
        echo "   Without Docker: cd $INSTALL_DIR && source venv/bin/activate && python main.py"
    else
        echo "   cd $INSTALL_DIR && source venv/bin/activate && python main.py"
    fi

    echo
    echo "3. Access the applications:"
    echo "   Main Dashboard: http://localhost:8000"
    echo "   API Documentation: http://localhost:8000/docs"
    echo "   n8n Workflows: http://localhost:5678"
    echo
    echo "4. Read the documentation:"
    echo "   User Guide: $INSTALL_DIR/docs/USER_GUIDE.md"
    echo "   API Documentation: $INSTALL_DIR/docs/API_DOCUMENTATION.md"
    echo "   Installation Guide: $INSTALL_DIR/docs/INSTALLATION.md"
    echo
    echo "5. For production deployment:"
    echo "   See $INSTALL_DIR/docs/DEPLOYMENT.md"
    echo
    echo "🆘 Need help?"
    echo "   GitHub Issues: https://github.com/pilotwaffle/n8n-YouTube-Video-Generator-system/issues"
    echo "   Documentation: https://pilotwaffle.github.io/n8n-YouTube-Video-Generator-system"
    echo
}

# Main installation function
main() {
    echo "🚀 n8n YouTube Video Generator System Installer"
    echo "=================================================="
    echo "Version: 4.0.0"
    echo "This script will install the complete system with all dependencies"
    echo

    check_root
    detect_os
    check_requirements
    clone_repository
    setup_python_env
    setup_node_env
    setup_config
    init_database
    run_tests

    # Optional setup
    setup_docker
    create_systemd_service

    print_next_steps
}

# Handle errors
trap 'log_error "Installation failed at line $LINENO"' ERR

# Run main function
main "$@"