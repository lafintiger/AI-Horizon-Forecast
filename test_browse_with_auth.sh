#!/bin/bash
# Test browse_entries with authentication

# Create a session and login
SESSION=$(mktemp)
curl -s -c $SESSION -X POST http://127.0.0.1:8000/login \
  -d "username=admin&password=admin123" \
  -H "Content-Type: application/x-www-form-urlencoded" > /dev/null

# Test browse_entries with authenticated session
echo "Testing browse_entries with authentication..."
response=$(curl -s -b $SESSION -w "\n%{http_code}" http://127.0.0.1:8000/browse_entries)
status_code=$(echo "$response" | tail -1)
content=$(echo "$response" | head -n -1)

if [ "$status_code" = "200" ]; then
    echo "✅ Browse Entries: WORKING (200)"
    if echo "$content" | grep -q "total_manual"; then
        echo "✅ Template Variables: Present"
    else
        echo "⚠️  Checking for manual entries count..."
        if echo "$content" | grep -q "Manual Entries"; then
            echo "✅ Manual Entries Section: Found"
        fi
    fi
    if echo "$content" | grep -q "Automated Collections"; then
        echo "✅ Automated Collections Section: Found"
    fi
else
    echo "❌ Browse Entries: FAILED ($status_code)"
    echo "$content" | head -20
fi

# Cleanup
rm -f $SESSION
