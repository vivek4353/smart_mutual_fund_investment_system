// Smart Mutual Fund - Main JavaScript

// Utility functions
function formatCurrency(amount) {
    return '₹' + parseFloat(amount).toLocaleString('en-IN', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.textContent = message;
    document.body.appendChild(alertDiv);
    setTimeout(() => alertDiv.remove(), 3000);
}

// Form validation
function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

function validateMobile(mobile) {
    return /^\d{10}$/.test(mobile);
}

function validatePAN(pan) {
    return /^[A-Z]{5}\d{4}[A-Z]$/.test(pan);
}

// OTP handling
let otpCountdown = null;

function startOtpCountdown(seconds) {
    const countdownElement = document.getElementById('countdown');
    if (!countdownElement) return;
    
    let remaining = seconds;
    countdownElement.textContent = `(${remaining}s)`;
    
    otpCountdown = setInterval(() => {
        remaining--;
        if (remaining <= 0) {
            clearInterval(otpCountdown);
            countdownElement.textContent = '';
        } else {
            countdownElement.textContent = `(${remaining}s)`;
        }
    }, 1000);
}

// SIP Calculator
function calculateSIP() {
    const monthlyInvestment = parseFloat(document.getElementById('monthlyInvestment')?.value) || 0;
    const years = parseFloat(document.getElementById('duration')?.value) || 0;
    const expectedReturn = parseFloat(document.getElementById('expectedReturn')?.value) || 0;
    
    if (monthlyInvestment <= 0 || years <= 0) {
        alert('Please enter valid values');
        return;
    }
    
    const monthlyRate = expectedReturn / 12 / 100;
    const months = years * 12;
    
    const futureValue = monthlyInvestment * ((Math.pow(1 + monthlyRate, months) - 1) / monthlyRate) * (1 + monthlyRate);
    const investedAmount = monthlyInvestment * months;
    const returns = futureValue - investedAmount;
    
    const maturityAmountEl = document.getElementById('maturityAmount');
    const investedAmountEl = document.getElementById('investedAmount');
    const returnsAmountEl = document.getElementById('returnsAmount');
    
    if (maturityAmountEl) {
        maturityAmountEl.textContent = '₹' + Math.round(futureValue).toLocaleString('en-IN');
    }
    if (investedAmountEl) {
        investedAmountEl.textContent = '₹' + investedAmount.toLocaleString('en-IN');
    }
    if (returnsAmountEl) {
        returnsAmountEl.textContent = '₹' + Math.round(returns).toLocaleString('en-IN');
    }
    
    const resultDiv = document.getElementById('calculatorResult');
    if (resultDiv) {
        resultDiv.style.display = 'block';
    }
}

// Unit calculator for investment
function calculateUnits() {
    const amount = parseFloat(document.getElementById('investmentAmount')?.value) || 0;
    const nav = parseFloat(document.getElementById('currentNav')?.value) || 0;
    
    if (amount > 0 && nav > 0) {
        const units = amount / nav;
        const unitsEl = document.getElementById('calculatedUnits');
        if (unitsEl) {
            unitsEl.textContent = units.toFixed(4);
        }
    }
}

// Redeem calculator
function calculateRedeemAmount() {
    const units = parseFloat(document.getElementById('redeemUnits')?.value) || 0;
    const nav = parseFloat(document.getElementById('currentNav')?.value) || 0;
    
    if (units > 0 && nav > 0) {
        const amount = units * nav;
        const amountEl = document.getElementById('redeemAmount');
        if (amountEl) {
            amountEl.textContent = '₹' + amount.toLocaleString('en-IN', {minimumFractionDigits: 2});
        }
    }
}

// Search functionality
function searchFunds() {
    const searchTerm = document.getElementById('searchInput')?.value.toLowerCase() || '';
    const rows = document.querySelectorAll('.fund-row');
    
    rows.forEach(row => {
        const name = row.dataset.name?.toLowerCase() || '';
        if (name.includes(searchTerm)) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
}

// Filter functionality
function filterFunds() {
    const category = document.getElementById('categoryFilter')?.value || '';
    const riskLevel = document.getElementById('riskFilter')?.value || '';
    const rows = document.querySelectorAll('.fund-row');
    
    rows.forEach(row => {
        const rowCategory = row.dataset.category || '';
        const rowRisk = row.dataset.risk || '';
        
        const categoryMatch = !category || rowCategory === category;
        const riskMatch = !riskLevel || rowRisk === riskLevel;
        
        if (categoryMatch && riskMatch) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
}

// Date formatting
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-IN', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
    });
}

// Table sorting
function sortTable(tableId, column) {
    const table = document.getElementById(tableId);
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    
    const isNumeric = rows[0]?.cells[column]?.textContent.includes('₹') || 
                      !isNaN(parseFloat(rows[0]?.cells[column]?.textContent));
    
    rows.sort((a, b) => {
        let aVal = a.cells[column]?.textContent.trim();
        let bVal = b.cells[column]?.textContent.trim();
        
        if (isNumeric) {
            aVal = parseFloat(aVal?.replace(/[₹,]/g, '')) || 0;
            bVal = parseFloat(bVal?.replace(/[₹,]/g, '')) || 0;
            return aVal - bVal;
        }
        
        return aVal.localeCompare(bVal);
    });
    
    rows.forEach(row => tbody.appendChild(row));
}

// Export to CSV
function exportToCSV(tableId, filename) {
    const table = document.getElementById(tableId);
    const rows = Array.from(table.querySelectorAll('tr'));
    
    const csv = rows.map(row => {
        const cells = Array.from(row.querySelectorAll('th, td'));
        return cells.map(cell => cell.textContent.trim()).join(',');
    }).join('\n');
    
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
}

// Print functionality
function printPage() {
    window.print();
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', function() {
    // Add event listeners for calculators
    const sipButton = document.querySelector('button[onclick="calculateSIP()"]');
    if (sipButton) {
        sipButton.addEventListener('click', calculateSIP);
    }
    
    // Add event listeners for filters
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.addEventListener('input', searchFunds);
    }
    
    // Auto-hide flash messages
    setTimeout(function() {
        const flashMessages = document.querySelectorAll('.flash-message');
        flashMessages.forEach(function(msg) {
            msg.style.opacity = '0';
            setTimeout(function() {
                msg.remove();
            }, 300);
        });
    }, 5000);
});

// Confirm actions
function confirmAction(message) {
    return confirm(message || 'Are you sure you want to proceed?');
}

// Loading state
function setLoading(button, loading) {
    if (loading) {
        button.disabled = true;
        button.dataset.originalText = button.textContent;
        button.textContent = 'Loading...';
    } else {
        button.disabled = false;
        button.textContent = button.dataset.originalText || button.textContent;
    }
}

// Admin Fund Management Functions

// Save new fund
function saveFund() {
    // Collect form data
    const formData = new FormData();
    formData.append('action', 'add');
    formData.append('fund_name', document.getElementById('fundName').value);
    formData.append('fund_code', document.getElementById('fundCode').value);
    formData.append('category', document.getElementById('fundCategory').value);
    formData.append('risk_level', document.getElementById('riskLevel').value);
    formData.append('fund_manager', document.getElementById('fundManager').value);
    formData.append('nav', document.getElementById('nav').value);
    formData.append('return_1yr', document.getElementById('returns1y').value || 0);
    formData.append('return_3yr', document.getElementById('returns3y').value || 0);
    formData.append('return_5yr', document.getElementById('returns5y').value || 0);
    formData.append('expense_ratio', document.getElementById('expenseRatio').value || 0);
    formData.append('min_investment', document.getElementById('minInvestment').value || 1000);
    formData.append('sip_minimum', document.getElementById('sipMinimum').value || 100);
    formData.append('fund_type', document.getElementById('fundType').value || 'Open-ended');
    
    // Validate required fields
    if (!formData.get('fund_name') || !formData.get('category') || !formData.get('risk_level') || !formData.get('nav')) {
        showNotification('Please fill in all required fields', 'error');
        return;
    }
    
    // Send AJAX request
    fetch('/admin/funds', {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification(data.message || 'Fund added successfully!', 'success');
            // Close modal
            const modal = bootstrap.Modal.getInstance(document.getElementById('addFundModal'));
            if (modal) {
                modal.hide();
            }
            // Reset form
            document.getElementById('addFundForm').reset();
            // Refresh page after short delay
            setTimeout(() => {
                window.location.reload();
            }, 1000);
        } else {
            showNotification(data.message || 'Failed to add fund', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred while saving the fund', 'error');
    });
}

// Show notification
function showNotification(message, type) {
    // Remove existing notifications
    const existingNotifications = document.querySelectorAll('.notification');
    existingNotifications.forEach(n => n.remove());
    
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `
        <div class="d-flex align-items-center">
            <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'} me-2"></i>
            <span>${message}</span>
        </div>
    `;
    document.body.appendChild(notification);
    
    // Auto-remove after 3 seconds
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease forwards';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// ================== ADMIN FUND MANAGEMENT FUNCTIONS ==================

// View fund details
function viewFund(fundId) {
    // Get fund data from the table row
    const row = document.querySelector(`tr[data-fund-id="${fundId}"]`);
    if (!row) {
        showNotification('Fund not found', 'error');
        return;
    }
    
    // Get data from the row
    const fundName = row.querySelector('td:nth-child(2) strong')?.textContent || '';
    const category = row.querySelector('td:nth-child(3) .category-badge')?.textContent || '';
    const risk = row.querySelector('td:nth-child(4) .risk-badge')?.textContent || '';
    const nav = row.querySelector('td:nth-child(5) strong')?.textContent?.replace('₹', '') || '0';
    const return1yr = row.querySelector('td:nth-child(6)')?.textContent?.replace('%', '').replace('+', '') || '0';
    const return3yr = row.querySelector('td:nth-child(7)')?.textContent?.replace('%', '').replace('+', '') || '0';
    const minInvest = row.querySelector('td:nth-child(8)')?.textContent?.replace('₹', '').replace(',', '') || '0';
    
    // Populate view modal
    document.getElementById('viewFundId').value = fundId;
    document.getElementById('viewFundName').textContent = fundName;
    document.getElementById('viewFundCode').textContent = row.querySelector('td:nth-child(2) small')?.textContent || 'N/A';
    document.getElementById('viewCategory').textContent = category;
    document.getElementById('viewRisk').textContent = risk;
    document.getElementById('viewManager').textContent = 'N/A';
    document.getElementById('viewNav').textContent = '₹' + nav;
    document.getElementById('viewExpense').textContent = 'N/A';
    document.getElementById('viewMinInvest').textContent = '₹' + minInvest;
    document.getElementById('viewSipMin').textContent = 'N/A';
    document.getElementById('viewReturn1Y').textContent = (parseFloat(return1yr) >= 0 ? '+' : '') + return1yr + '%';
    document.getElementById('viewReturn3Y').textContent = (parseFloat(return3yr) >= 0 ? '+' : '') + return3yr + '%';
    document.getElementById('viewReturn5Y').textContent = 'N/A';
    
    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('viewFundModal'));
    modal.show();
}

// Edit fund from view modal
function editFundFromView() {
    const fundId = document.getElementById('viewFundId').value;
    if (fundId) {
        // Close view modal
        const viewModal = bootstrap.Modal.getInstance(document.getElementById('viewFundModal'));
        if (viewModal) {
            viewModal.hide();
        }
        // Open edit modal
        setTimeout(() => editFund(fundId), 300);
    }
}

// Edit fund
function editFund(fundId) {
    // Get fund data from the table row
    const row = document.querySelector(`tr[data-fund-id="${fundId}"]`);
    if (!row) {
        showNotification('Fund not found', 'error');
        return;
    }
    
    // Get data from the row
    const fundName = row.querySelector('td:nth-child(2) strong')?.textContent || '';
    const category = row.querySelector('td:nth-child(3) .category-badge')?.textContent || '';
    const risk = row.querySelector('td:nth-child(4) .risk-badge')?.textContent || '';
    const nav = row.querySelector('td:nth-child(5) strong')?.textContent?.replace('₹', '') || '0';
    
    // Populate edit modal
    document.getElementById('editFundId').value = fundId;
    document.getElementById('editFundName').value = fundName;
    document.getElementById('editFundCode').value = row.querySelector('td:nth-child(2) small')?.textContent || '';
    
    // Set category dropdown
    const categorySelect = document.getElementById('editFundCategory');
    categorySelect.value = category;
    
    // Set risk level dropdown
    const riskSelect = document.getElementById('editRiskLevel');
    riskSelect.value = risk;
    
    document.getElementById('editNav').value = nav;
    
    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('editFundModal'));
    modal.show();
}

// Update fund
function updateFund() {
    const fundId = document.getElementById('editFundId').value;
    if (!fundId) {
        showNotification('Fund ID not found', 'error');
        return;
    }
    
    // Collect form data
    const formData = new FormData();
    formData.append('action', 'edit');
    formData.append('fund_id', fundId);
    formData.append('fund_name', document.getElementById('editFundName').value);
    formData.append('fund_code', document.getElementById('editFundCode').value || '');
    formData.append('category', document.getElementById('editFundCategory').value);
    formData.append('risk_level', document.getElementById('editRiskLevel').value);
    formData.append('fund_manager', document.getElementById('editFundManager').value || '');
    formData.append('nav', document.getElementById('editNav').value);
    formData.append('return_1yr', '0');
    formData.append('return_3yr', '0');
    formData.append('expense_ratio', '0');
    formData.append('min_investment', '500');
    formData.append('description', '');
    
    // Validate required fields
    if (!formData.get('fund_name') || !formData.get('category') || !formData.get('risk_level') || !formData.get('nav')) {
        showNotification('Please fill in all required fields', 'error');
        return;
    }
    
    // Send AJAX request
    fetch('/admin/funds', {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification(data.message || 'Fund updated successfully!', 'success');
            // Close modal
            const modal = bootstrap.Modal.getInstance(document.getElementById('editFundModal'));
            if (modal) {
                modal.hide();
            }
            // Refresh page after short delay
            setTimeout(() => {
                window.location.reload();
            }, 1000);
        } else {
            showNotification(data.message || 'Failed to update fund', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred while updating the fund', 'error');
    });
}

// Delete fund
function deleteFund(fundId, fundName) {
    if (!confirmAction(`Are you sure you want to delete "${fundName}"?`)) {
        return;
    }
    
    // Collect form data
    const formData = new FormData();
    formData.append('action', 'delete');
    formData.append('fund_id', fundId);
    
    // Send AJAX request
    fetch('/admin/funds', {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification(data.message || 'Fund deleted successfully!', 'success');
            // Refresh page after short delay
            setTimeout(() => {
                window.location.reload();
            }, 1000);
        } else {
            showNotification(data.message || 'Failed to delete fund', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred while deleting the fund', 'error');
    });
}

// Update NAV
function updateNav(fundId) {
    // Get fund data from the table row
    const row = document.querySelector(`tr[data-fund-id="${fundId}"]`);
    if (!row) {
        showNotification('Fund not found', 'error');
        return;
    }
    
    // Get data from the row
    const fundName = row.querySelector('td:nth-child(2) strong')?.textContent || '';
    const nav = row.querySelector('td:nth-child(5) strong')?.textContent?.replace('₹', '') || '0';
    
    // Populate update NAV modal
    document.getElementById('navFundName').value = fundName;
    document.getElementById('currentNav').value = nav;
    document.getElementById('newNav').value = '';
    document.getElementById('navDate').value = new Date().toISOString().split('T')[0];
    document.getElementById('navReason').value = '';
    
    // Store fund ID for later use
    document.getElementById('navFundName').dataset.fundId = fundId;
    
    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('updateNavModal'));
    modal.show();
}

// Save NAV update
function saveNavUpdate() {
    const fundName = document.getElementById('navFundName').value;
    const fundId = document.getElementById('navFundName').dataset.fundId;
    const newNav = document.getElementById('newNav').value;
    
    if (!newNav || parseFloat(newNav) <= 0) {
        showNotification('Please enter a valid NAV value', 'error');
        return;
    }
    
    // Collect form data
    const formData = new FormData();
    formData.append('action', 'update_nav');
    formData.append('fund_id', fundId);
    formData.append('new_nav', newNav);
    
    // Send AJAX request
    fetch('/admin/funds', {
        method: 'POST',
        body: formData,
        headers: {
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification(data.message || 'NAV updated successfully!', 'success');
            // Close modal
            const modal = bootstrap.Modal.getInstance(document.getElementById('updateNavModal'));
            if (modal) {
                modal.hide();
            }
            // Refresh page after short delay
            setTimeout(() => {
                window.location.reload();
            }, 1000);
        } else {
            showNotification(data.message || 'Failed to update NAV', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred while updating the NAV', 'error');
    });
}

// Export data
function exportData() {
    // Get all visible fund rows
    const rows = document.querySelectorAll('#fundsTableBody tr:not([style*="display: none"]):not(.no-data)');
    
    if (rows.length === 0) {
        showNotification('No data to export', 'error');
        return;
    }
    
    // Create CSV content
    let csv = 'Fund Name,Category,Risk Level,NAV,1Y Returns,3Y Returns,Min Investment,Status\n';
    
    rows.forEach(row => {
        const fundName = row.querySelector('td:nth-child(2) strong')?.textContent || '';
        const category = row.querySelector('td:nth-child(3)')?.textContent?.trim() || '';
        const risk = row.querySelector('td:nth-child(4)')?.textContent?.trim() || '';
        const nav = row.querySelector('td:nth-child(5)')?.textContent?.replace('₹', '').trim() || '';
        const return1yr = row.querySelector('td:nth-child(6)')?.textContent?.trim() || '';
        const return3yr = row.querySelector('td:nth-child(7)')?.textContent?.trim() || '';
        const minInvest = row.querySelector('td:nth-child(8)')?.textContent?.replace('₹', '').trim() || '';
        const status = row.querySelector('td:nth-child(9) .badge')?.textContent?.trim() || '';
        
        csv += `"${fundName}","${category}","${risk}","${nav}","${return1yr}","${return3yr}","${minInvest}","${status}"\n`;
    });
    
    // Download CSV
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `funds_export_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    
    showNotification('Data exported successfully!', 'success');
}

// Bulk delete
function bulkDelete() {
    const checkedBoxes = document.querySelectorAll('.fund-checkbox:checked');
    
    if (checkedBoxes.length === 0) {
        showNotification('Please select at least one fund to delete', 'error');
        return;
    }
    
    if (!confirmAction(`Are you sure you want to delete ${checkedBoxes.length} selected fund(s)?`)) {
        return;
    }
    
    let deletedCount = 0;
    const totalToDelete = checkedBoxes.length;
    
    checkedBoxes.forEach(checkbox => {
        const row = checkbox.closest('tr');
        const fundId = row?.dataset?.fundId;
        
        if (fundId) {
            const formData = new FormData();
            formData.append('action', 'delete');
            formData.append('fund_id', fundId);
            
            fetch('/admin/funds', {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(response => response.json())
            .then(data => {
                deletedCount++;
                if (deletedCount === totalToDelete) {
                    showNotification(`${deletedCount} fund(s) deleted successfully!`, 'success');
                    setTimeout(() => window.location.reload(), 1000);
                }
            })
            .catch(error => {
                console.error('Error:', error);
                deletedCount++;
            });
        } else {
            deletedCount++;
        }
    });
}
