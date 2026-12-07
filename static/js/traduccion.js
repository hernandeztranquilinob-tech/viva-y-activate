// IDIOMA GLOBAL DE VIVE Y ACTÍVATE

function cambiarIdioma() {

    const idiomaGuardado = localStorage.getItem("idiomaVive");
    
    const nuevoIdioma = idiomaGuardado === "en" ? "es" : "en";

    localStorage.setItem("idiomaVive", nuevoIdioma);

    aplicarIdioma(nuevoIdioma);
}


// APLICAR IDIOMA A TODA LA PÁGINA

function aplicarIdioma(idioma) {

    document.documentElement.lang = idioma;

    // Traducir todos los textos

    document.querySelectorAll("[data-es][data-en]").forEach(elemento => {

        elemento.textContent = elemento.getAttribute(
            "data-" + idioma
        );

    });

    // Traducir títulos de pestañas

    const titulo = document.querySelector("title");

    if (titulo) {

        titulo.textContent = idioma === "en"
            ? "Vive y Actívate"
            : "Vive y Actívate";

    }

    // Cambiar el texto del mismo botón

    const boton = document.getElementById("botonIdioma");

    if (boton) {

        boton.textContent = idioma === "es"
            ? "🌐 English"
            : "🌐 Español";

    }

}


// CONSERVAR EL IDIOMA AL CAMBIAR DE PÁGINA

document.addEventListener("DOMContentLoaded", function() {

    const idiomaGuardado =
        localStorage.getItem("idiomaVive") || "es";

    aplicarIdioma(idiomaGuardado);

});