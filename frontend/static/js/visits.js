/**
 * Sistema de rastreo de visitas para usuarios anónimos.
 * El backend conserva la identidad firmada y deriva los metadatos HTTP.
 */

/**
 * Registra una visita en el backend.
 * @param {string} page - Página visitada.
 * @returns {Promise<object>} Resultado del registro.
 */
async function recordVisit(page = window.location.pathname) {
    try {
        const response = await fetch('/api/visits/register', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ page })
        });

        const result = await response.json();

        if (result.success) {
            console.log('✅ Visita registrada exitosamente');
        } else {
            console.warn('⚠️ Error registrando visita:', result.message);
        }

        return result;
    } catch (error) {
        console.error('❌ Error registrando visita:', error);
        return {
            success: false,
            message: error.message
        };
    }
}

/**
 * Obtiene la información de visita de la sesión autenticada actual.
 * @returns {Promise<object|null>} Información del visitante.
 */
async function getVisitorInfo() {
    try {
        const response = await fetch('/api/visits/info', {
            method: 'GET'
        });
        const result = await response.json();

        if (result.success && result.data) {
            return result.data;
        }
        return null;
    } catch (error) {
        console.error('Error obteniendo info del visitante:', error);
        return null;
    }
}

/**
 * Obtiene estadísticas generales para una sesión autenticada.
 * @returns {Promise<object|null>} Estadísticas de visitas.
 */
async function getVisitStatistics() {
    try {
        const response = await fetch('/api/visits/statistics', {
            method: 'GET'
        });
        const result = await response.json();

        if (result.success) {
            return result.statistics;
        }
        return null;
    } catch (error) {
        console.error('Error obteniendo estadísticas:', error);
        return null;
    }
}

/** Inicializa el rastreo cuando el DOM está listo. */
function initializeVisitTracking() {
    document.addEventListener('DOMContentLoaded', function() {
        recordVisit();
    });
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() {
        if (document.body) {
            recordVisit();
        }
    });
} else {
    recordVisit();
}
