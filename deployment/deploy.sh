#!/bin/bash
# =============================================================================
# Smart Cabinet Deployment Script
# Production deployment automation for Docker Compose
# =============================================================================

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_FILE="$DEPLOY_DIR/docker-compose.yml"
ENV_FILE="$DEPLOY_DIR/.env"
BACKUP_DIR="$DEPLOY_DIR/backups"
LOG_FILE="$DEPLOY_DIR/deploy.log"

# =============================================================================
# Functions
# =============================================================================

log() {
    local level=$1
    shift
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo -e "${timestamp} [${level}] $message" | tee -a "$LOG_FILE"
}

log_info() { log "${GREEN}INFO${NC}" "$*"; }
log_warn() { log "${YELLOW}WARN${NC}" "$*"; }
log_error() { log "${RED}ERROR${NC}" "$*"; }
log_step() { log "${CYAN}STEP${NC}" "$*"; }

check_docker() {
    log_step "Checking Docker installation..."
    
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed. Please install Docker first."
        log_error "Visit: https://docs.docker.com/get-docker/"
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log_error "Docker Compose is not installed. Please install Docker Compose."
        log_error "Visit: https://docs.docker.com/compose/install/"
        exit 1
    fi
    
    local docker_version=$(docker --version)
    local compose_version=$(docker-compose version 2>/dev/null || docker compose version)
    
    log_info "Docker: $docker_version"
    log_info "Compose: $compose_version"
}

load_env() {
    log_step "Loading environment configuration..."
    
    if [ ! -f "$ENV_FILE" ]; then
        log_error "Environment file not found: $ENV_FILE"
        log_error "Please copy .env.example to .env and configure it."
        exit 1
    fi
    
    set -a
    source "$ENV_FILE"
    set +a
    
    # Validate required variables
    if [ -z "$POSTGRES_PASSWORD" ] || [ "$POSTGRES_PASSWORD" == "CHANGE_ME_"* ]; then
        log_error "POSTGRES_PASSWORD is not set or using default value."
        log_error "Please update .env with a secure password."
        exit 1
    fi
    
    if [ -z "$SECRET_KEY" ] || [ "$SECRET_KEY" == "CHANGE_ME_"* ]; then
        log_error "SECRET_KEY is not set or using default value."
        log_error "Please update .env with a secure secret key."
        exit 1
    fi
    
    log_info "Environment loaded successfully"
}

pull_images() {
    log_step "Pulling latest images..."
    docker-compose -f "$COMPOSE_FILE" pull
}

build_images() {
    log_step "Building Docker images..."
    docker-compose -f "$COMPOSE_FILE" build --no-cache
}

build_images_incremental() {
    log_step "Building Docker images (incremental)..."
    docker-compose -f "$COMPOSE_FILE" build
}

start_services() {
    log_step "Starting services..."
    docker-compose -f "$COMPOSE_FILE" up -d
    log_info "Services started"
}

start_with_build() {
    log_step "Building and starting services..."
    docker-compose -f "$COMPOSE_FILE" up -d --build
}

stop_services() {
    log_step "Stopping services..."
    docker-compose -f "$COMPOSE_FILE" down
    log_info "Services stopped"
}

restart_services() {
    log_step "Restarting services..."
    stop_services
    sleep 2
    start_services
}

show_status() {
    log_step "Service Status:"
    echo ""
    docker-compose -f "$COMPOSE_FILE" ps
    echo ""
}

show_logs() {
    local service="${1:-}"
    local lines="${2:-100}"
    
    if [ -n "$service" ]; then
        log_step "Showing logs for: $service (last $lines lines)"
        docker-compose -f "$COMPOSE_FILE" logs --tail="$lines" -f "$service"
    else
        log_step "Showing all logs (last $lines lines)"
        docker-compose -f "$COMPOSE_FILE" logs --tail="$lines" -f
    fi
}

wait_for_db() {
    log_step "Waiting for database to be ready..."
    local max_attempts=30
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if docker-compose -f "$COMPOSE_FILE" exec -T postgres pg_isready -U postgres > /dev/null 2>&1; then
            log_info "Database is ready"
            return 0
        fi
        log_info "Attempt $attempt/$max_attempts - waiting..."
        sleep 2
        attempt=$((attempt + 1))
    done
    
    log_error "Database failed to become ready"
    return 1
}

run_migrations() {
    log_step "Running database migrations..."
    
    # Run migrations
    docker-compose -f "$COMPOSE_FILE" run --rm migrate
    
    if [ $? -eq 0 ]; then
        log_info "Migrations completed successfully"
    else
        log_error "Migrations failed"
        return 1
    fi
}

backup_database() {
    log_step "Creating database backup..."
    
    mkdir -p "$BACKUP_DIR"
    
    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_file="$BACKUP_DIR/db_backup_${timestamp}.sql"
    
    # Run backup container
    docker-compose -f "$COMPOSE_FILE" run --rm \
        -e POSTGRES_HOST=postgres \
        -e POSTGRES_DB=${POSTGRES_DB:-smartcabinet} \
        -e POSTGRES_USER=${POSTGRES_USER:-postgres} \
        -e POSTGRES_PASSWORD="$POSTGRES_PASSWORD" \
        -e BACKUP_DIR=/backups \
        backup
    
    if [ $? -eq 0 ]; then
        log_info "Backup completed: $BACKUP_DIR"
    else
        log_error "Backup failed"
    fi
}

restore_database() {
    local backup_file=$1
    
    if [ -z "$backup_file" ]; then
        log_error "Please specify a backup file to restore"
        log_error "Usage: $0 restore <backup_file.sql.gz>"
        log_error ""
        log_error "Available backups:"
        ls -la "$BACKUP_DIR"/db_backup_*.sql.gz 2>/dev/null || echo "No backups found"
        exit 1
    fi
    
    if [ ! -f "$backup_file" ]; then
        log_error "Backup file not found: $backup_file"
        exit 1
    fi
    
    log_warn "This will restore the database from: $backup_file"
    log_warn "All current data will be lost!"
    read -p "Are you sure? (yes/no): " -r
    if [[ ! $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
        log_info "Restore cancelled"
        exit 0
    fi
    
    log_step "Restoring database..."
    
    # Stop backend
    docker-compose -f "$COMPOSE_FILE" stop backend
    
    # Run restore
    chmod +x "$DEPLOY_DIR/scripts/restore.sh"
    POSTGRES_PASSWORD="$POSTGRES_PASSWORD" POSTGRES_DB="${POSTGRES_DB:-smartcabinet}" \
        POSTGRES_USER="${POSTGRES_USER:-postgres}" \
        bash "$DEPLOY_DIR/scripts/restore.sh" "$backup_file"
    
    log_info "Restore completed"
}

cleanup() {
    log_step "Cleaning up Docker resources..."
    
    log_info "Removing unused containers..."
    docker container prune -f
    
    log_info "Removing unused images..."
    docker image prune -f
    
    log_info "Removing unused volumes..."
    docker volume prune -f
    
    log_info "Cleanup complete"
}

full_cleanup() {
    log_warn "This will remove ALL containers, images, volumes, and networks!"
    log_warn "This is a destructive operation!"
    read -p "Are you sure? (yes/no): " -r
    if [[ ! $REPLY =~ ^[Yy][Ee][Ss]$ ]]; then
        log_info "Cleanup cancelled"
        exit 0
    fi
    
    log_step "Performing full cleanup..."
    docker-compose -f "$COMPOSE_FILE" down -v --rmi all
    cleanup
}

check_health() {
    log_step "Checking service health..."
    
    local services=("postgres" "redis" "backend" "nginx")
    local all_healthy=true
    
    for service in "${services[@]}"; do
        local status=$(docker inspect --format='{{.State.Health.Status}}' smartcabinet-$service 2>/dev/null || echo "not found")
        if [ "$status" == "healthy" ]; then
            echo -e "  ${service}: ${GREEN}healthy${NC}"
        else
            echo -e "  ${service}: ${RED}${status}${NC}"
            all_healthy=false
        fi
    done
    
    if [ "$all_healthy" = true ]; then
        log_info "All services are healthy"
        return 0
    else
        log_warn "Some services are not healthy"
        return 1
    fi
}

scale_backend() {
    local replicas=${1:-2}
    log_step "Scaling backend to $replicas replicas..."
    docker-compose -f "$COMPOSE_FILE" up -d --scale backend=$replicas
}

show_stats() {
    log_step "Resource Usage:"
    docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}"
}

usage() {
    echo ""
    echo -e "${CYAN}Smart Cabinet Deployment Script${NC}"
    echo ""
    echo "Usage: $0 <command> [options]"
    echo ""
    echo -e "${GREEN}Commands:${NC}"
    echo "  deploy           Full deployment (build, migrate, start)"
    echo "  start            Start services"
    echo "  stop             Stop services"
    echo "  restart          Restart services"
    echo "  build            Build images"
    echo "  rebuild          Rebuild images (no cache)"
    echo "  pull             Pull latest images"
    echo "  logs [svc]       Show logs (optionally for specific service)"
    echo "  status           Show service status"
    echo "  health           Check service health"
    echo "  migrate          Run database migrations"
    echo "  backup           Backup database"
    echo "  restore <file>   Restore database from backup"
    echo "  cleanup          Clean up unused Docker resources"
    echo "  full-cleanup     Remove ALL containers, images, volumes"
    echo "  scale <n>        Scale backend to n replicas"
    echo "  stats            Show resource usage"
    echo "  help             Show this help message"
    echo ""
    echo -e "${GREEN}Examples:${NC}"
    echo "  $0 deploy                # Full deployment"
    echo "  $0 logs backend          # View backend logs"
    echo "  $0 restore backup.sql.gz # Restore from backup"
    echo "  $0 scale 4               # Scale to 4 backend instances"
    echo ""
}

# =============================================================================
# Main
# =============================================================================

case "${1:-}" in
    deploy)
        check_docker
        load_env
        log_info "Starting full deployment..."
        build_images_incremental
        start_services
        sleep 5
        check_health
        log_info "Deployment complete!"
        echo ""
        echo "Services:"
        docker-compose -f "$COMPOSE_FILE" ps
        echo ""
        echo "Endpoints:"
        echo "  API:      http://localhost:${BACKEND_PORT:-8000}"
        echo "  Swagger:  http://localhost:${BACKEND_PORT:-8000}/docs"
        echo "  Grafana:  http://localhost:${GRAFANA_PORT:-3000}"
        echo "  Prometheus: http://localhost:${PROMETHEUS_PORT:-9090}"
        ;;
    start)
        check_docker
        load_env
        start_services
        show_status
        ;;
    stop)
        load_env
        stop_services
        ;;
    restart)
        check_docker
        load_env
        restart_services
        show_status
        ;;
    build)
        check_docker
        load_env
        build_images
        ;;
    rebuild)
        check_docker
        load_env
        build_images
        ;;
    pull)
        check_docker
        load_env
        pull_images
        ;;
    logs)
        load_env
        show_logs "$2" "${3:-100}"
        ;;
    status)
        load_env
        show_status
        ;;
    health)
        check_health
        ;;
    migrate)
        check_docker
        load_env
        run_migrations
        ;;
    backup)
        check_docker
        load_env
        backup_database
        ;;
    restore)
        check_docker
        load_env
        restore_database "$2"
        ;;
    cleanup)
        cleanup
        ;;
    full-cleanup)
        full_cleanup
        ;;
    scale)
        check_docker
        load_env
        scale_backend "${2:-2}"
        ;;
    stats)
        show_stats
        ;;
    help|--help|-h)
        usage
        ;;
    *)
        log_error "Unknown command: $1"
        usage
        exit 1
        ;;
esac
