#!/bin/bash
#
# Deploy MDF Troubled Loan Notice Agent API to Google Cloud Run
#
# Usage:
#   ./deploy_to_cloud_run.sh [PROJECT_ID] [REGION]
#
# Example:
#   ./deploy_to_cloud_run.sh my-project-id us-central1
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_ID=${1:-""}
REGION=${2:-"us-central1"}
SERVICE_NAME="mdf-notice-agent"
REPOSITORY_NAME="mdf-agent"

# Helper functions
print_header() {
    echo -e "\n${GREEN}========================================${NC}"
    echo -e "${GREEN}$1${NC}"
    echo -e "${GREEN}========================================${NC}\n"
}

print_info() {
    echo -e "${YELLOW}➜${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Check prerequisites
print_header "Checking Prerequisites"

if [ -z "$PROJECT_ID" ]; then
    print_error "Project ID is required"
    echo "Usage: ./deploy_to_cloud_run.sh [PROJECT_ID] [REGION]"
    exit 1
fi

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    print_error "gcloud CLI is not installed"
    echo "Install from: https://cloud.google.com/sdk/docs/install"
    exit 1
fi
print_success "gcloud CLI is installed"

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed"
    echo "Install from: https://docs.docker.com/get-docker/"
    exit 1
fi
print_success "Docker is installed"

# Check credential files
if [ ! -f "credentials/service-account-key.json" ]; then
    print_error "credentials/service-account-key.json not found"
    exit 1
fi
print_success "credentials/service-account-key.json found"

if [ ! -f "credentials/oauth_credentials.json" ]; then
    print_error "credentials/oauth_credentials.json not found"
    exit 1
fi
print_success "credentials/oauth_credentials.json found"

if [ ! -f "credentials/gmail_token.pickle" ]; then
    print_error "credentials/gmail_token.pickle not found"
    exit 1
fi
print_success "credentials/gmail_token.pickle found"

# Set project
print_header "Setting Google Cloud Project"
gcloud config set project $PROJECT_ID
print_success "Project set to: $PROJECT_ID"

# Enable required APIs
print_header "Enabling Required APIs"
print_info "Enabling Cloud Build API..."
gcloud services enable cloudbuild.googleapis.com --quiet
print_success "Cloud Build API enabled"

print_info "Enabling Cloud Run API..."
gcloud services enable run.googleapis.com --quiet
print_success "Cloud Run API enabled"

print_info "Enabling Artifact Registry API..."
gcloud services enable artifactregistry.googleapis.com --quiet
print_success "Artifact Registry API enabled"

print_info "Enabling Secret Manager API..."
gcloud services enable secretmanager.googleapis.com --quiet
print_success "Secret Manager API enabled"

# Create Artifact Registry repository
print_header "Setting Up Artifact Registry"
if gcloud artifacts repositories describe $REPOSITORY_NAME \
    --location=$REGION &> /dev/null; then
    print_info "Repository already exists: $REPOSITORY_NAME"
else
    print_info "Creating Artifact Registry repository..."
    gcloud artifacts repositories create $REPOSITORY_NAME \
        --repository-format=docker \
        --location=$REGION \
        --description="MDF Troubled Loan Notice Agent container images"
    print_success "Repository created: $REPOSITORY_NAME"
fi

# Create or update secrets
print_header "Managing Secrets"

create_or_update_secret() {
    local secret_name=$1
    local file_path=$2

    if gcloud secrets describe $secret_name &> /dev/null; then
        print_info "Updating secret: $secret_name"
        gcloud secrets versions add $secret_name --data-file=$file_path
    else
        print_info "Creating secret: $secret_name"
        gcloud secrets create $secret_name --data-file=$file_path
    fi
    print_success "Secret ready: $secret_name"
}

create_or_update_secret "service-account-key" "credentials/service-account-key.json"
create_or_update_secret "oauth-credentials" "credentials/oauth_credentials.json"
create_or_update_secret "gmail-token" "credentials/gmail_token.pickle"

# Build and push container
print_header "Building Container Image"
IMAGE_URL="$REGION-docker.pkg.dev/$PROJECT_ID/$REPOSITORY_NAME/$SERVICE_NAME:latest"

print_info "Building and pushing image..."
gcloud builds submit --tag $IMAGE_URL

print_success "Image built and pushed: $IMAGE_URL"

# Deploy to Cloud Run
print_header "Deploying to Cloud Run"

print_info "Deploying service..."
gcloud run deploy $SERVICE_NAME \
    --image $IMAGE_URL \
    --platform managed \
    --region $REGION \
    --allow-unauthenticated \
    --memory 2Gi \
    --cpu 2 \
    --timeout 900 \
    --max-instances 10 \
    --set-secrets="/app/credentials/service-account-key.json=service-account-key:latest,/app/credentials/oauth_credentials.json=oauth-credentials:latest,/app/credentials/gmail_token.pickle=gmail-token:latest"

print_success "Service deployed successfully"

# Get service URL
print_header "Deployment Complete"
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME --region $REGION --format 'value(status.url)')

echo -e "\n${GREEN}✓ Deployment successful!${NC}\n"
echo "Service URL: $SERVICE_URL"
echo ""
echo "Test endpoints:"
echo "  Health:       curl $SERVICE_URL/api/health"
echo "  Review Queue: curl -X POST $SERVICE_URL/api/review-queue -H 'Content-Type: application/json' -d '{\"csv_filename\": \"MDF Troubled Loan Schedule_1.csv\"}'"
echo "  API Docs:     $SERVICE_URL/docs"
echo ""
echo "View logs:"
echo "  gcloud run logs read $SERVICE_NAME --region $REGION --limit 50"
echo ""
echo "View metrics:"
echo "  https://console.cloud.google.com/run/detail/$REGION/$SERVICE_NAME/metrics?project=$PROJECT_ID"
echo ""
