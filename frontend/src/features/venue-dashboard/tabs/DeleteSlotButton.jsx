import { Trash2 } from "lucide-react";
import { Button } from "../../../components/ui/button";
import {
  AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent,
  AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle, AlertDialogTrigger,
} from "../../../components/ui/alert-dialog";

export const CONVERTED_LABEL = { concert: "concert", karaoke: "karaoké", spectacle: "spectacle" };

export const DeleteSlotButton = ({ slot, onConfirm }) => (
  <AlertDialog>
    <AlertDialogTrigger asChild>
      <Button
        variant="outline"
        className="rounded-full gap-2 text-red-400 border-red-500/40 hover:bg-red-500/10"
        data-testid={`delete-slot-${slot.id}`}
        onClick={(e) => e.stopPropagation()}
      >
        <Trash2 className="w-4 h-4" /> Supprimer
      </Button>
    </AlertDialogTrigger>
    <AlertDialogContent onClick={(e) => e.stopPropagation()}>
      <AlertDialogHeader>
        <AlertDialogTitle>Supprimer ce créneau ?</AlertDialogTitle>
        <AlertDialogDescription>
          {slot.converted_kind
            ? `${slot.title || "Créneau"} du ${slot.date} a déjà été transformé en ${CONVERTED_LABEL[slot.converted_kind]} : la carte sera retirée de cet onglet, l’événement créé et l'artiste retenu sont conservés. Les autres candidats en attente seront prévenus.`
            : `${slot.title || "Créneau"} du ${slot.date}. Les artistes qui ont postulé seront prévenus. Cette action est définitive.`}
        </AlertDialogDescription>
      </AlertDialogHeader>
      <AlertDialogFooter>
        <AlertDialogCancel data-testid={`delete-slot-cancel-${slot.id}`}>Annuler</AlertDialogCancel>
        <AlertDialogAction
          className="bg-red-600 hover:bg-red-700"
          data-testid={`delete-slot-confirm-${slot.id}`}
          onClick={() => onConfirm(slot.id)}
        >
          Supprimer
        </AlertDialogAction>
      </AlertDialogFooter>
    </AlertDialogContent>
  </AlertDialog>
);
