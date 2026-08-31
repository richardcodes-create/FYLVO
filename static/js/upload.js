const uploadForm = document.getElementById("uploadForm");

const uploadButton = document.getElementById("uploadButton");

const uploadProgress = document.getElementById("uploadProgress");

const progressBar = document.getElementById("progressBar");

const progressText = document.getElementById("progressText");

const uploadStatus = document.getElementById("uploadStatus");

const dropZone = document.getElementById("dropZone");

const fileInput = document.getElementById("file");

const selectedFile = document.getElementById("selectedFile");

const fileName = document.getElementById("fileName");

const fileSize = document.getElementById("fileSize");

const removeFile = document.getElementById("removeFile");



/* =========================
   OPEN FILE PICKER
========================= */

dropZone.addEventListener("click", function () {

    fileInput.click();

});



/* =========================
   FILE SELECTED
========================= */

fileInput.addEventListener("change", function () {

    if (fileInput.files.length > 0) {

        showSelectedFile(fileInput.files[0]);

    }

});



/* =========================
   SHOW SELECTED FILE
========================= */

function showSelectedFile(file) {

    fileName.textContent = file.name;

    fileSize.textContent =
        formatFileSize(file.size);

    selectedFile.classList.add("active");

    dropZone.classList.add("has-file");

}



/* =========================
   FORMAT FILE SIZE
========================= */

function formatFileSize(bytes) {

    if (bytes === 0) {
        return "0 Bytes";
    }

    const units = [
        "Bytes",
        "KB",
        "MB",
        "GB"
    ];

    const index = Math.floor(
        Math.log(bytes) / Math.log(1024)
    );

    return (
        parseFloat(
            (
                bytes /
                Math.pow(1024, index)
            ).toFixed(2)
        )
        + " "
        + units[index]
    );

}



/* =========================
   REMOVE FILE
========================= */

removeFile.addEventListener(
    "click",
    function (event) {

        event.stopPropagation();

        fileInput.value = "";

        selectedFile.classList.remove("active");

        dropZone.classList.remove("has-file");

        fileName.textContent =
            "No file selected";

        fileSize.textContent =
            "—";

    }
);



/* =========================
   DRAG OVER
========================= */

dropZone.addEventListener(
    "dragover",
    function (event) {

        event.preventDefault();

        event.stopPropagation();

        dropZone.classList.add("dragging");

    }
);



/* =========================
   DRAG ENTER
========================= */

dropZone.addEventListener(
    "dragenter",
    function (event) {

        event.preventDefault();

        event.stopPropagation();

        dropZone.classList.add("dragging");

    }
);



/* =========================
   DRAG LEAVE
========================= */

dropZone.addEventListener(
    "dragleave",
    function (event) {

        event.preventDefault();

        event.stopPropagation();

        dropZone.classList.remove("dragging");

    }
);



/* =========================
   DROP FILE
========================= */

dropZone.addEventListener(
    "drop",
    function (event) {

        event.preventDefault();

        event.stopPropagation();

        dropZone.classList.remove("dragging");

        const files =
            event.dataTransfer.files;

        if (files.length === 0) {
            return;
        }

        const file = files[0];

        /*
         * Put the dropped file
         * into the real file input.
         */

        try {

            const dataTransfer =
                new DataTransfer();

            dataTransfer.items.add(file);

            fileInput.files =
                dataTransfer.files;

        } catch (error) {

            console.log(
                "Could not assign dropped file:",
                error
            );

        }

        showSelectedFile(file);

    }
);



/* =========================
   UPLOAD FORM
========================= */

uploadForm.addEventListener(
    "submit",
    function (event) {

        event.preventDefault();

        if (fileInput.files.length === 0) {

            alert("Please select a file first.");

            return;

        }


        const formData =
            new FormData(uploadForm);

        const xhr =
            new XMLHttpRequest();


        uploadButton.disabled = true;

        uploadButton.textContent =
            "Uploading...";


        uploadProgress.classList.add(
            "active"
        );


        uploadStatus.textContent =
            "Uploading your file...";


        progressBar.style.width =
            "0%";


        progressText.textContent =
            "0%";



        /* UPLOAD PROGRESS */

        xhr.upload.addEventListener(
            "progress",
            function (event) {

                if (event.lengthComputable) {

                    const percent =
                        Math.round(
                            (
                                event.loaded /
                                event.total
                            ) * 100
                        );


                    progressBar.style.width =
                        percent + "%";


                    progressText.textContent =
                        percent + "%";

                }

            }
        );



        /* UPLOAD COMPLETE */

        xhr.addEventListener(
            "load",
            function () {

                if (
                    xhr.status >= 200 &&
                    xhr.status < 300
                ) {

                    uploadStatus.textContent =
                        "Upload complete!";


                    progressBar.style.width =
                        "100%";


                    progressText.textContent =
                        "100%";


                    setTimeout(
                        function () {

                            document.open();

                            document.write(
                                xhr.responseText
                            );

                            document.close();

                        },
                        500
                    );

                } else {

                    uploadStatus.textContent =
                        "Upload failed. Please try again.";

                    uploadButton.disabled =
                        false;

                    uploadButton.textContent =
                        "Upload File";

                }

            }
        );



        /* NETWORK ERROR */

        xhr.addEventListener(
            "error",
            function () {

                uploadStatus.textContent =
                    "Something went wrong.";

                uploadButton.disabled =
                    false;

                uploadButton.textContent =
                    "Upload File";

            }
        );



        /* UPLOAD CANCELLED */

        xhr.addEventListener(
            "abort",
            function () {

                uploadStatus.textContent =
                    "Upload cancelled.";

                uploadButton.disabled =
                    false;

                uploadButton.textContent =
                    "Upload File";

            }
        );



        /* SEND FILE */

        xhr.open(
            "POST",
            uploadForm.action,
            true
        );

        xhr.send(formData);

    }
);