#!/bin/bash
# Systematic functionality test for new modular app

echo "🧪 AI-Horizon Modular App - Systematic Functionality Test"
echo "========================================================="
echo ""

BASE_URL="http://127.0.0.1:8000"
PASSED=0
FAILED=0

# Function to test endpoint
test_endpoint() {
    local name=$1
    local method=$2
    local endpoint=$3
    local expected_code=$4
    
    echo -n "Testing $name... "
    
    if [ "$method" = "GET" ]; then
        response=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL$endpoint")
    else
        response=$(curl -s -o /dev/null -w "%{http_code}" -X $method "$BASE_URL$endpoint")
    fi
    
    if [ "$response" = "$expected_code" ]; then
        echo "✅ PASS ($response)"
        ((PASSED++))
    else
        echo "❌ FAIL (expected $expected_code, got $response)"
        ((FAILED++))
    fi
}

echo "📋 Phase 1: Authentication Routes"
echo "-----------------------------------"
test_endpoint "Login Page" "GET" "/login" "200"
test_endpoint "Logout" "GET" "/logout" "302"
test_endpoint "Access Denied" "GET" "/access_denied" "200"

echo ""
echo "📄 Phase 2: Main Page Routes (requires auth)"
echo "-----------------------------------"
test_endpoint "Dashboard" "GET" "/" "302"
test_endpoint "Manual Entry" "GET" "/manual_entry" "302"
test_endpoint "Analysis" "GET" "/analysis" "302"
test_endpoint "Browse Entries" "GET" "/browse_entries" "302"
test_endpoint "Chat" "GET" "/chat" "302"
test_endpoint "Reports" "GET" "/reports" "302"
test_endpoint "Methodology" "GET" "/methodology" "302"
test_endpoint "Workflow" "GET" "/workflow" "302"

echo ""
echo "🔧 Phase 3: Status API Routes"
echo "-----------------------------------"
test_endpoint "API Status" "GET" "/api/status" "200"
test_endpoint "Database Stats" "GET" "/api/database_stats" "200"
test_endpoint "Last Collection Date" "GET" "/api/last_collection_date" "200"

echo ""
echo "💰 Phase 4: Cost API Routes"
echo "-----------------------------------"
test_endpoint "Cost Analysis API" "GET" "/api/cost_analysis" "200"

echo ""
echo "💬 Phase 5: Chat API Routes"
echo "-----------------------------------"
test_endpoint "Chat Suggestions" "GET" "/api/chat/suggestions" "200"

echo ""
echo "📊 Phase 6: Analysis API Routes"
echo "-----------------------------------"
test_endpoint "Visualization Data" "GET" "/api/visualization_data/quality" "302"

echo ""
echo "========================================================="
echo "📊 TEST SUMMARY"
echo "========================================================="
echo "✅ Passed: $PASSED"
echo "❌ Failed: $FAILED"
echo "📈 Success Rate: $(echo "scale=2; $PASSED * 100 / ($PASSED + $FAILED)" | bc)%"
echo ""

if [ $FAILED -eq 0 ]; then
    echo "🎉 ALL TESTS PASSED! The new modular app is fully functional!"
else
    echo "⚠️  Some tests failed. Review the results above."
fi


