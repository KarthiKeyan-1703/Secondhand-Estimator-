// Category Form Dynamic Tab Switching Helper
function switchCategoryTab(categoryName) {
    const tabInput = document.getElementById('selectedCategoryInput');
    if (tabInput) {
        tabInput.value = categoryName;
    }
}
