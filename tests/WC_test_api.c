#include <stdio.h>
#include "../src/WC_reservation.h"

int main(int argc, char *argv[])
{
    WC_RechercheNL r;
    char erreur[200];

    if (argc < 2) {
        printf("Usage : ./test_api \"Tunis Paris le 15 novembre pas cher\"\n");
        return 1;
    }
    if (!WC_ia_api_disponible()) {
        printf("Definis d'abord la cle : export CLE_API=...\n");
        return 1;
    }
    if (!WC_ia_api_rechercher(argv[1], &r, erreur, sizeof(erreur))) {
        printf("ECHEC : %s\n", erreur);
        return 1;
    }
    printf("Depart  : [%s]\nArrivee : [%s]\nDate    : [%s]\nPas cher: %s\n",
           r.depart, r.arrivee, r.date, r.pasCher ? "oui" : "non");
    return 0;
}
