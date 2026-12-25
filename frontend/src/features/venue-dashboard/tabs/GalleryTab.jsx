import { Button } from "../../../components/ui/button";
import { Music, Loader2, Plus, Trash2, X, Check, ImageIcon } from "lucide-react";
import { useState } from "react";
import ImageCropper from "../../../components/ui/image-cropper";
import { GALLERY_TAGS, tagOf } from "../../../data/galleryTags";

export default function GalleryTab({
  gallery,
  galleryTags = [],
  onTagPhoto,
  uploadingPhoto,
  uploadGalleryPhoto,
  deleteGalleryPhoto,
  setGalleryPhotoAsCover
}) {
  const [selectedPhotos, setSelectedPhotos] = useState([]);
  const [viewingPhoto, setViewingPhoto] = useState(null);
  const [coverSrc, setCoverSrc] = useState(null);

  const togglePhotoSelection = (photo) => {
    if (selectedPhotos.includes(photo)) {
      setSelectedPhotos(selectedPhotos.filter(p => p !== photo));
    } else {
      setSelectedPhotos([...selectedPhotos, photo]);
    }
  };

  const deleteSelectedPhotos = async () => {
    if (selectedPhotos.length === 0) return;
    
    if (window.confirm(`Supprimer ${selectedPhotos.length} photo(s) ?`)) {
      for (const photo of selectedPhotos) {
        await deleteGalleryPhoto(photo);
      }
      setSelectedPhotos([]);
    }
  };

  return (
    <>
    <div className="space-y-6">
      <div className="glassmorphism rounded-2xl p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="font-heading font-semibold text-xl">📸 Galerie Photos</h2>
            <p className="text-sm text-muted-foreground mt-1">
              {gallery.length}/5 photos
              {selectedPhotos.length > 0 && (
                <span className="ml-2 text-primary">• {selectedPhotos.length} sélectionnée(s)</span>
              )}
            </p>
          </div>
          <div className="flex gap-2">
            {selectedPhotos.length > 0 && (
              <Button
                onClick={deleteSelectedPhotos}
                variant="destructive"
                size="sm"
                className="rounded-full gap-2"
              >
                <Trash2 className="w-4 h-4" />
                Supprimer ({selectedPhotos.length})
              </Button>
            )}
            <div className="relative">
              <input
                type="file"
                accept="image/*"
                multiple
                data-testid="gallery-upload-input"
                onChange={(e) => { if (e.target.files?.length) uploadGalleryPhoto(e.target.files); e.target.value = ""; }}
                className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                disabled={uploadingPhoto || gallery.length >= 5}
              />
              <Button 
                disabled={uploadingPhoto || gallery.length >= 5}
                className="bg-primary hover:bg-primary/90 rounded-full gap-2"
              >
                {uploadingPhoto ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Upload...
                  </>
                ) : (
                  <>
                    <Plus className="w-4 h-4" />
                    Ajouter des photos
                  </>
                )}
              </Button>
            </div>
          </div>
        </div>

        {/* Build 327i — conseils photos */}
        <div className="mb-5 p-4 rounded-xl border border-primary/25 bg-primary/5" data-testid="gallery-tips">
          <p className="font-semibold text-sm mb-2">💡 5 photos maximum : choisissez celles qui aident les artistes à se projeter</p>
          <ul className="text-sm text-muted-foreground space-y-1 list-disc pl-5">
            <li><span className="text-white">L’endroit où jouent les artistes</span> : la scène ou l’espace dédié dans l’établissement</li>
            <li><span className="text-white">La façade</span> : pour que les artistes et le public vous reconnaissent en arrivant</li>
            <li><span className="text-white">Une vue générale de l’intérieur</span> : la salle, le bar, la capacité d’accueil</li>
            <li><span className="text-white">Le matériel disponible</span> : sono, éclairage, backline… si vous en avez</li>
            <li><span className="text-white">Une soirée avec du public</span> : l’ambiance réelle d’un concert ou d’un bœuf</li>
          </ul>
          {gallery.length > 5 && (
            <p className="text-xs text-amber-300 mt-2" data-testid="gallery-over-limit">Votre galerie compte {gallery.length} photos : elles restent visibles, mais vous ne pourrez en ajouter qu’après être revenu à moins de 5.</p>
          )}
        </div>

        {gallery.length === 0 ? (
          <div className="text-center py-12 text-muted-foreground border-2 border-dashed border-white/10 rounded-xl">
            <Music className="w-12 h-12 mx-auto mb-4 opacity-50" />
            <p>Aucune photo dans la galerie</p>
            <p className="text-sm mt-2">Ajoutez jusqu’à 5 photos (scène, façade, intérieur…). Vous pouvez en sélectionner plusieurs à la fois.</p>
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
            {gallery.map((photo, index) => {
              const isSelected = selectedPhotos.includes(photo);
              return (
                <div key={`venue-gallery-${photo}-${index}`} className="space-y-2">
                <div 
                  className={`relative group aspect-square overflow-hidden rounded-lg border-2 transition-all cursor-pointer ${
                    isSelected 
                      ? 'border-primary ring-2 ring-primary/50' 
                      : 'border-white/10 hover:border-primary/30'
                  }`}
                >
                  <img 
                    src={photo} 
                    alt={`Photo ${index + 1}`} 
                    className="w-full h-full object-cover"
                    loading="lazy"
                    onClick={() => setViewingPhoto(photo)}
                    onError={(e) => {
                      e.target.src = 'data:image/svg+xml,%3Csvg xmlns="http://www.w3.org/2000/svg" width="150" height="150"%3E%3Crect fill="%23333" width="150" height="150"/%3E%3Ctext x="50%25" y="50%25" dominant-baseline="middle" text-anchor="middle" fill="%23999" font-size="40"%3E❌%3C/text%3E%3C/svg%3E';
                    }}
                  />
                  
                  {setGalleryPhotoAsCover && (
                    <button
                      type="button"
                      title="Utiliser comme image de fond"
                      data-testid={`gallery-cover-btn-${index}`}
                      onClick={(e) => { e.stopPropagation(); setCoverSrc(photo); }}
                      className="absolute bottom-2 left-2 right-2 z-10 text-[11px] font-medium rounded-full bg-black/70 hover:bg-primary text-white py-1 opacity-0 group-hover:opacity-100 focus:opacity-100 transition-opacity"
                    >
                      🖼️ Image de fond
                    </button>
                  )}

                  {/* Checkbox de sélection */}
                  <div 
                    className="absolute top-2 right-2 z-10"
                    onClick={(e) => {
                      e.stopPropagation();
                      togglePhotoSelection(photo);
                    }}
                  >
                    <div className={`w-6 h-6 rounded-full flex items-center justify-center transition-all ${
                      isSelected 
                        ? 'bg-primary' 
                        : 'bg-black/50 hover:bg-black/70 border border-white/30'
                    }`}>
                      {isSelected && <Check className="w-4 h-4 text-white" />}
                    </div>
                  </div>
                </div>
                {onTagPhoto && (
                  <select value={tagOf(galleryTags, photo)} onChange={(e) => onTagPhoto(photo, e.target.value)}
                    data-testid={`gallery-tag-select-${index}`} aria-label="Thème de la photo"
                    className={`w-full h-8 px-2 rounded-full text-xs bg-black/30 border ${tagOf(galleryTags, photo) ? "border-primary/50 text-white" : "border-white/10 text-muted-foreground"}`}>
                    <option value="">🏷️ Choisir un thème</option>
                    {GALLERY_TAGS.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
                  </select>
                )}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Modal d'agrandissement */}
      {viewingPhoto && (
        <div 
          className="fixed inset-0 z-50 bg-black/90 flex items-center justify-center p-4"
          onClick={() => setViewingPhoto(null)}
        >
          <div className="relative max-w-4xl max-h-[90vh] w-full">
            <Button
              onClick={() => setViewingPhoto(null)}
              variant="ghost"
              size="icon"
              className="absolute -top-12 right-0 text-white hover:bg-white/10 rounded-full"
            >
              <X className="w-6 h-6" />
            </Button>
            <img 
              src={viewingPhoto} 
              alt="Photo agrandie" 
              className="w-full h-full object-contain rounded-lg"
              onClick={(e) => e.stopPropagation()}
            />
            {setGalleryPhotoAsCover && (
              <div className="flex justify-center mt-4" onClick={(e) => e.stopPropagation()}>
                <Button
                  onClick={() => { setCoverSrc(viewingPhoto); setViewingPhoto(null); }}
                  className="rounded-full gap-2 bg-primary hover:bg-primary/90"
                  data-testid="gallery-set-cover-btn"
                >
                  <ImageIcon className="w-4 h-4" />
                  Utiliser comme image de fond
                </Button>
              </div>
            )}
          </div>
        </div>
      )}
      {coverSrc && (
        <ImageCropper
          open
          imageSrc={coverSrc}
          aspectRatio="1920/400"
          outputWidth={1920}
          outputHeight={400}
          hint="Déplacez et zoomez pour cadrer votre image de fond (1920x400 px)"
          onCropComplete={async (blob) => { setCoverSrc(null); if (blob) await setGalleryPhotoAsCover(blob); }}
          onCancel={() => setCoverSrc(null)}
        />
      )}
    </div>
    </>
  );
}
