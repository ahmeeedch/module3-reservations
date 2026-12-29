#include <stdio.h>
#include <stdlib.h>
#include "../src/WC_reservation.h"
#include "../src/WC_reservation.h"

int main(int argc, char *argv[])
{
    static WC_Reservation liste[MAX_RESERVATIONS];
    size_t n = 0;
    size_t i;
    int id;
    char WC_chemin[128];
    char erreur[200];

    if (argc < 2) {
        printf("Usage : ./test_carte ID_RESERVATION [fichier.pdf|fichier.png]\n");
        return 1;
    }

    id = atoi(argv[1]);
    if (!WC_chargerReservations(CHEMIN_RESERVATIONS, liste,
                             MAX_RESERVATIONS, &n)) {
        printf("Impossible de lire %s\n", CHEMIN_RESERVATIONS);
        return 1;
    }

    for (i = 0; i < n; i++) {
        if (liste[i].id != id)
            continue;

        if (argc >= 3)
            snprintf(WC_chemin, sizeof(WC_chemin), "%s", argv[2]);
        else
            snprintf(WC_chemin, sizeof(WC_chemin), "carte_%d.pdf", id);

        if (!WC_carte_creer(&liste[i], WC_chemin, erreur, sizeof(erreur))) {
            printf("ECHEC : %s\n", erreur);
            return 1;
        }
        printf("Carte creee : %s\n", WC_chemin);
        return 0;
    }

    printf("Reservation %d introuvable.\n", id);
    return 1;
}
