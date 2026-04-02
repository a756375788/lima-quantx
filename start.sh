#!/bin/bash
# ============================================
# 猎马QuantX - 启动脚本
# ============================================

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 项目目录
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$PROJECT_DIR/backend"
FRONTEND_DIR="$PROJECT_DIR/frontend"

# 日志函数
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

# 检查依赖
check_dependencies() {
    log_info "检查依赖..."
    
    # 检查Python
    if ! command -v python3 &> /dev/null; then
        log_error "未安装Python3，请先安装Python 3.10+"
        exit 1
    fi
    
    # 检查Node.js
    if ! command -v node &> /dev/null; then
        log_error "未安装Node.js，请先安装Node.js 18+"
        exit 1
    fi
    
    # 检查Redis
    if ! command -v redis-cli &> /dev/null; then
        log_warning "未检测到Redis，部分功能可能无法使用"
    fi
    
    log_success "依赖检查完成"
}

# 启动后端
start_backend() {
    log_info "启动后端服务..."
    
    cd "$BACKEND_DIR"
    
    # 检查虚拟环境
    if [ ! -d "venv" ]; then
        log_info "创建Python虚拟环境..."
        python3 -m venv venv
    fi
    
    # 激活虚拟环境
    source venv/bin/activate
    
    # 安装依赖
    log_info "安装后端依赖..."
    pip install -q -r requirements.txt
    
    # 启动服务
    log_info "启动FastAPI服务..."
    python -m web.api &
    BACKEND_PID=$!
    
    # 等待服务启动
    sleep 3
    
    if curl -s http://localhost:8000/ > /dev/null; then
        log_success "后端服务启动成功 (PID: $BACKEND_PID)"
        echo $BACKEND_PID > "$PROJECT_DIR/backend.pid"
    else
        log_error "后端服务启动失败"
        exit 1
    fi
}

# 启动前端
start_frontend() {
    log_info "启动前端服务..."
    
    cd "$FRONTEND_DIR"
    
    # 安装依赖
    if [ ! -d "node_modules" ]; then
        log_info "安装前端依赖..."
        npm install
    fi
    
    # 开发模式启动
    log_info "启动Vite开发服务器..."
    npm run dev &
    FRONTEND_PID=$!
    
    log_success "前端服务启动成功 (PID: $FRONTEND_PID)"
    echo $FRONTEND_PID > "$PROJECT_DIR/frontend.pid"
}

# 停止服务
stop_services() {
    log_info "停止服务..."
    
    if [ -f "$PROJECT_DIR/backend.pid" ]; then
        kill $(cat "$PROJECT_DIR/backend.pid") 2>/dev/null || true
        rm "$PROJECT_DIR/backend.pid"
        log_success "后端服务已停止"
    fi
    
    if [ -f "$PROJECT_DIR/frontend.pid" ]; then
        kill $(cat "$PROJECT_DIR/frontend.pid") 2>/dev/null || true
        rm "$PROJECT_DIR/frontend.pid"
        log_success "前端服务已停止"
    fi
}

# 显示状态
show_status() {
    log_info "系统状态:"
    
    # 检查后端
    if curl -s http://localhost:8000/ > /dev/null 2>&1; then
        log_success "后端服务: 运行中 (http://localhost:8000)"
    else
        log_error "后端服务: 未运行"
    fi
    
    # 检查前端
    if curl -s http://localhost:5173/ > /dev/null 2>&1; then
        log_success "前端服务: 运行中 (http://localhost:5173)"
    else
        log_error "前端服务: 未运行"
    fi
}

# 显示帮助
show_help() {
    cat << EOF
猎马QuantX - AI量化交易系统

用法: ./start.sh [命令]

命令:
    start       启动所有服务
    stop        停止所有服务
    restart     重启所有服务
    status      查看服务状态
    backend     仅启动后端
    frontend    仅启动前端
    help        显示帮助信息

示例:
    ./start.sh start      # 启动系统
    ./start.sh stop       # 停止系统
    ./start.sh restart    # 重启系统

EOF
}

# 主函数
main() {
    case "${1:-start}" in
        start)
            check_dependencies
            start_backend
            start_frontend
            log_success "猎马QuantX 启动完成!"
            log_info "后端API: http://localhost:8000"
            log_info "前端界面: http://localhost:5173"
            log_info "按 Ctrl+C 停止服务"
            wait
            ;;
        stop)
            stop_services
            ;;
        restart)
            stop_services
            sleep 2
            check_dependencies
            start_backend
            start_frontend
            ;;
        status)
            show_status
            ;;
        backend)
            check_dependencies
            start_backend
            wait
            ;;
        frontend)
            check_dependencies
            start_frontend
            wait
            ;;
        help)
            show_help
            ;;
        *)
            log_error "未知命令: $1"
            show_help
            exit 1
            ;;
    esac
}

# 捕获退出信号
trap stop_services EXIT

# 运行主函数
main "$@"
