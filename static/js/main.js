document.addEventListener('DOMContentLoaded', function() {
    // Auto-dismiss flash alerts after 5 seconds
    document.querySelectorAll('.alert-dismissible').forEach(function(alertEl) {
        setTimeout(function() {
            const instance = bootstrap.Alert.getOrCreateInstance(alertEl);
            if (instance) instance.close();
        }, 5000);
    });
});
